"""Start a bounded, detached handset observation. Only our temporary files are writable."""
import os, re, shlex, subprocess as sp, sys, time
from pathlib import Path
os.umask(0o077)
here=Path(__file__).resolve().parent
out=here.parent/'private/external-display'
out.mkdir(exist_ok=True,parents=True)
adb=['/opt/homebrew/bin/adb','-d','shell','-T']
def remote(cmd, data=None):
    shell='test "$(getprop ro.product.device)" = b4q && su -c '+shlex.quote('umask 077; '+cmd)
    return sp.run(adb+[shell],input=data,stdout=sp.PIPE,check=True,timeout=14).stdout
def valid(s):
    if not re.fullmatch(r'/data/local/tmp/b4q-monitor\.[A-Za-z0-9]{6}',s): raise ValueError(s)
    return s
def main(mode):
    index=out/'session'
    if mode=='start':
        d=valid(remote('mktemp -d /data/local/tmp/b4q-monitor.XXXXXX').decode().strip())
        index.write_text(d)
        remote('cat > '+d+'/probe.sh',(here/'probe.sh').read_bytes())
        remote(f'cd {d} || exit 3; nohup setsid /system/bin/sh ./probe.sh {d} </dev/null >run.log 2>&1 &')
        time.sleep(2)
    d=valid(index.read_text())
    if mode=='finish':
        remote(f'cd {d} && touch finish')
        time.sleep(2)
    if mode=='cleanup':
        if not (out/Path(d).name/'changes').read_text().endswith('done\n'): raise RuntimeError('not collected')
        remote(f'cd {d} && rm -f changes heartbeat events run.log finish probe.sh && cd / && rmdir {d}')
        return
    dest=out/Path(d).name
    dest.mkdir(exist_ok=True)
    for name in ('changes','heartbeat','events','run.log'):
        b=remote(f'cd {d} && cat {name}')
        if name=='events' and (dest/name).exists():
            b=b''.join(dict.fromkeys(((dest/name).read_bytes()+b).splitlines(True)))
        (dest/name).write_bytes(b)
        print(name,len(b),b.decode(errors='replace')[-720:])
if __name__=='__main__':
    if len(sys.argv)!=2 or sys.argv[1] not in ('start','status','finish','cleanup'): raise SystemExit('start/status/finish/cleanup')
    main(sys.argv[1])
