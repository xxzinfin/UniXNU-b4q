"""Validate the offline investigation against the original b4q capture and pinned source."""
from pathlib import Path
import hashlib, os, re, shutil, subprocess as sp, tempfile
here=Path(__file__).resolve().parent
root=here.parent
src=root/'sources/b4q-dp-lab'
cap=root/'private/external-display'
def run(*args,**kwargs):
    return sp.check_output(args,text=True,**kwargs).strip()
def check():
    if not __debug__: raise SystemExit('Run without -O')
    for row in (here/'files.lock').read_text().splitlines():
        sha,path=row.split()
        assert run('git','hash-object',src/path)==sha,path
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)/'test'
        shutil.copytree(src,work)
        patch=here/'b4q-dp-trace.patch'
        run('git','apply','--check',patch,cwd=work)
        run('git','apply',patch,cwd=work)
        assert sum(p.read_text().count('"B4QDP ') for p in work.rglob('*.c'))==13
        run('git','apply','--reverse','--check',patch,cwd=work)
        run('git','apply','--reverse',patch,cwd=work)
        assert all((work/p.relative_to(src)).read_bytes()==p.read_bytes() for p in src.rglob('*.c'))
        print('PASS 13 source pins and 13 trace sites. Patch applies and reverses on the selected source.')
        conf=work/'vendor/qcom/opensource/display-drivers/config'
        (conf/'Makefile').write_text('include gki_waipiodisp.conf\nall:\n\t@echo "$(CONFIG_DRM_MSM_DP) $(CONFIG_SECDP)"\n')
        # Scope is boolean unset/y only. Match the Kconfig representation of disabled flags.
        fragment=[x for x in (here/'b4q-dp.config').read_text().splitlines() if x.startswith('CONFIG_')]
        assert fragment==['CONFIG_SEC_DISPLAYPORT=y']
        for on in [False,True]:
            flags=fragment if on else []
            mk=run('make','-s',*flags,cwd=conf,env={k:os.environ[k] for k in ('PATH','HOME','TMPDIR') if k in os.environ})
            text=run('clang','-E','-dM','-x','c','-',cwd=conf,input='#define IS_ENABLED(x) (x)\n'+
                ('#define CONFIG_SEC_DISPLAYPORT 1\n' if on else '')+'#include "gki_waipiodispconf.h"\n')
            assert mk==('y y' if on else 'y')
            assert ('#define CONFIG_SECDP 1' in text)==on
            assert '#define CONFIG_DRM_MSM_DP 1' in text
            print('PASS Waipio Make + C preprocessing: SEC_DISPLAYPORT', 'y' if on else 'unset',
                  '=> DRM_MSM_DP=y, SECDP='+('y' if on else 'unset'))
    q4=(src/'comparison/q4q_osrc_defconfig').read_text()
    assert 'CONFIG_SEC_DISPLAYPORT=y' in q4 and '# CONFIG_TYPEC_DP_ALTMODE is not set' in q4
    print('PASS q4q reference config only (different kernel release)')
    for row in (here/'modules.lock').read_text().splitlines():
        sha,name=row.split()
        assert hashlib.sha256((cap/name).read_bytes()).hexdigest()==sha
    manager=(cap/'usb_typec_manager.ko').read_bytes()
    assert b'__ksymtab_manager_notifier_register\x00' in manager
    assert b'usb_host: no support DP' in manager and b'usb_host: support DP' not in manager
    syms={r.split()[-1] for r in run('/opt/homebrew/opt/llvm/bin/llvm-nm',cap/'msm_drm.ko').splitlines() if r.strip()}
    assert {'dp_display_bind','altmode_register_client','dp_altmode_register','fsa4480_switch_event'}<=syms
    assert not {'secdp_pdic_noti_cb','manager_notifier_register'} & syms
    print('PASS captured modules: no-support string, generic altmode present, Samsung DP notifier symbols absent')
    state=(cap/'b4q-monitor.qdnUNJ/changes').read_text()
    assert all('usbpd_type=110;cc_pin_status='+pin in state for pin in '12')
    assert not re.search(r'card\d+-(DP|HDMI)-',state)
    ev=(cap/'insert-events.txt').read_text()
    pos=0
    for key in ('0xFF018043','EnterMode ACK','DP_Pin_Assignment_C','vdm_command[11], vdm_response[1]',
                'vendor_id = 0xff01','dest:DP id:ID_DP_LINK_CONF sub1:03','dest:DP id:ID_DP_HPD sub1:01'):
        pos=ev.index(key,pos)+len(key)
    print('PASS both CC orientations observed. CC2 trace: DP mode, pin C, Configure ACK, HPD high, no DP connector sampled.')
    print('No kernel compiled or deployed by this test. AUX and main-link connectivity remain unknown.')

def stock_path():
    # This check intentionally applies only to the pinned stock binary above.
    llvm=Path('/opt/homebrew/opt/llvm/bin')
    ko=cap/'msm_drm.ko'
    strings=run(llvm/'llvm-readelf','-p','.rodata',ko)
    for marker in ('38ded] qcom,dp_display','38dfd] .6[drm-dp] disabled displayport!', '6882f] connectors'):
        assert marker in strings,marker
    asm=run(llvm/'llvm-objdump','-dr','--disassemble-symbols=msm_pdev_probe',ko)
    cursor=0
    for pattern in (r'1ddd8c:.*\.rodata\+0x38ded',r'1ddd90:.*\.rodata\+0x38dfd',
                    r'1ddd94:.*\.rodata\+0x6882f',r'1ddda0:.*w2, #0xf\b',
                    r'1ddda8:.*CALL26\s+strncmp',r'1dddac:.*cbz\s+w0, 0x1ddde8',
                    r'1dddc4:.*CALL26\s+component_match_add_release',
                    r'1dddc8:.*mov\s+x0, x21',r'1dddd4:.*CALL26\s+of_parse_phandle',
                    r'1ddde8:.*mov\s+x0, x24',r'1dddec:.*CALL26\s+printk',
                    r'1dddf0:.*b\s+0x1dddc8'):
        match=re.search(pattern,asm[cursor:])
        assert match,pattern
        cursor+=match.end()
    rows=(cap/'connector-tree.txt').read_text().splitlines()
    props={k:bytes.fromhex(v) for k,v in (row.split() for row in rows[1:6])}
    kms='qcom,mdss_mdp@ae00000/'
    dp='qcom,dp_display@ae90000/'
    assert props[kms+'compatible']==b'qcom,sde-kms\0'
    assert props[dp+'compatible']==b'qcom,dp-display\0'
    cells=props[kms+'connectors']
    assert len(cells)==28 and cells[24:28]==props[dp+'phandle']==bytes.fromhex('00000507')
    assert rows[6].endswith('/msm-dp-display') and rows[7].endswith('/msm_drm')
    assert set(rows[8:])=={'card0-DSI-1','card0-DSI-2','card0-Virtual-1'}
    print('PASS stock msm_pdev_probe skips DP component matching. Live DT index 6 = 0x507, platform bound, no DRM DP connector.')

if __name__=='__main__':
    check()
    stock_path()
