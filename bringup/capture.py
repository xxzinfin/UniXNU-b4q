import json,time,zlib,struct,select
def snapshot(out,p):
    def read():
        if not select.select([p.stdout],[],[],6)[0]:raise TimeoutError('QMP timeout')
        return json.loads(p.stdout.readline())
    assert 'QMP' in read()
    def call(op,**kwargs):
        p.stdin.write(json.dumps(dict(execute=op,arguments=kwargs)).encode()+b'\n')
        p.stdin.flush()
        while True:
            r=read()
            if 'event' not in r:
                if 'error' in r:raise RuntimeError(r)
                return r['return']
    call('qmp_capabilities'); call('cont')
    symbols={s.split()[2]:s.split()[0] for s in (out/'symbols.txt').read_text().splitlines() if len(s.split())==3}
    halt=int(symbols['_halt_all_cpus'],16)
    for i in range(160):
        time.sleep(.05)
        if p.poll()!=None:raise RuntimeError('QEMU exited early')
        pc=call('query-cpus-fast')
        if len(pc)!=1:raise RuntimeError('Expected one CPU')
        if (out/'xnu.trace').stat().st_size>4000000:
            state=call('human-monitor-command',**{'command-line':'info registers'})
            import re
            pos=re.search(r'PC=([0-9a-f]+)',state)
            if pos and halt<=int(pos[1],16)<halt+128:break
    time.sleep(.4)
    call('stop')
    call('pmemsave',val=0x42000000,size=4320*2640,filename=str((out/'console.raw').resolve()))
    regs=call('human-monitor-command',**{'command-line':'info registers'})
    (out/'registers.txt').write_text(regs)
    import re
    def readmem(name,kind):
        reply=call('human-monitor-command',**{'command-line':'x /1'+kind+'x 0x'+symbols[name]})
        value=re.search(r':\s+0x([0-9a-f]+)',reply)
        if not value:raise ValueError(reply[:160])
        return int(value[1],16)
    status={}
    if '_source_corecrypto14_status' in symbols:
        status['provider']=readmem('_source_corecrypto14_status','w')
    for n in ['_debugger_panic_str','_debug_buf_base','_debug_buf_ptr']:
        status[n]=hex(readmem(n,'g'))
    a=int(status['_debugger_panic_str'],16)
    if a>=0xfffffff007004000:
        raw=call('human-monitor-command',**{'command-line':'x /256bx '+hex(a)})
        status['panic_format']=bytes(int(v,16) for v in re.findall(r'0x([a-f0-9]{2})\b',raw)).split(b'\0')[0].decode(errors='replace')
    (out/'status.json').write_text(json.dumps(status,indent=2)+'\n')
    print('QEMU kernel state',str(status)[:360])
    call('quit')
def encode(out):
    raw=(out/'console.raw').read_bytes()
    assert len(raw)==4320*2640
    def chunk(tag,b):
        return struct.pack('>I',len(b))+tag+b+struct.pack('>I',zlib.crc32(tag+b))
    rgb=bytearray(1080*2640*3)
    for i in range(3):rgb[i::3]=raw[2-i::4]
    rows=b''.join(b'\0'+rgb[j:j+3240] for j in range(0,len(rgb),3240))
    (out/'console.png').write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',1080,2640,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(rows))+chunk(b'IEND',b''))
    assert raw.count(bytes([0,255,255,255])) > 2000 and raw.count(bytes([255]*4)) > 5000
    print('Display snapshot',raw.count(b'\x00\xff\xff\xff'),'yellow pixels')
