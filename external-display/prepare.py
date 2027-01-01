"""Rebuild the scratch source from verified local inputs, leaving original files alone."""
from pathlib import Path
import difflib, hashlib, shutil, subprocess as sp, os
os.chdir(Path(__file__).resolve().parents[1])
out=Path('build/dp')
src=out/'src'
raw=Path('private/external-display')
lab=Path('sources/b4q-dp-lab')
vendor=Path('sources/b4q-dp-vendor')
assert sp.check_output(['git','-C',vendor,'rev-parse','HEAD'],text=True).strip()=='bbfd76cc69941008b14d6fad932182b96762a932'
for line in Path('external-display/build-inputs.lock').read_text().splitlines():
    sha,path=line.split(maxsplit=1)
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==sha,path
for d in ('headers','A','B','vendor-include/linux'):(out/d).mkdir(exist_ok=True,parents=True)
sp.run(['tar','-xf',raw/'kheaders.tar.xz','-C',out/'headers'],check=True)
shutil.copy('sources/b4q-dp-headers/include/linux/qcom_scm.h',out/'vendor-include/linux/')
shutil.copytree(lab,src,dirs_exist_ok=True)
for s in (vendor,Path('sources/b4q-dp-extra')):
    shutil.copytree(s/'vendor',src/'vendor',dirs_exist_ok=True)
for line in Path('external-display/files.lock').read_text().splitlines():
    sha,path=line.split()
    assert sp.check_output(['git','hash-object',src/path],text=True).strip()==sha,path
sp.run(['patch','-s','-p1','-i',Path('external-display/b4q-dp-trace.patch').resolve()],cwd=src,check=True)
# Fix vendor diagnostic format types on the scratch copy only, including two
# error paths where a PLL rate was being printed as a pointer to a string.
msm=Path('vendor/qcom/opensource/display-drivers/msm')
delta=[]
def adjust(path,edits):
    rel=msm/path
    original=(src/rel).read_text()
    s=original
    for old,new in edits:
        if s.count(old)!=1:raise ValueError((path,old,s.count(old)))
        s=s.replace(old,new)
    delta.extend(difflib.unified_diff(original.splitlines(True),s.splitlines(True),'a/'+str(rel),'b/'+str(rel)))
    (src/rel).write_text(s)
for nm in ('4','5'):
    adjust('dp/dp_pll_'+nm+'nm.c',[('pll rate %s set failed','pll rate %lu set failed')]+([('vco_div rate: %lld','vco_div rate: %lu')] if nm=='5' else []))
adjust('dp/dp_power.c',[(k+': %d',k+': %ld') for k in ('Unable to get DP pixel RCG parent','Unable to get XO clk','Unable to get DP pixel1 clk RCG')])
adjust('dp/dp_aux.c',[('hpd_low or cable_lost %d','hpd_low or cable_lost %zd')])
adjust('dp/dp_display.c',[('mode->name, fps, num_lm, num_lm, avail_res->num_lm','mode->name, fps, num_lm, avail_res->num_lm')])
adjust('dp/dp_panel.c',[('increase HBLANK_MARGIN to %d. (PLUS%d)','increase HBLANK_MARGIN to %lld. (PLUS%lld)')])
adjust('dp/dp_parser.c',[('mask:%x latency:%ld','mask:%x latency:%u')])
adjust('sde/sde_kms.c',[('mem for disp %d invalid: add:%lx size:%lx','mem for disp %d invalid: add:%lx size:%x')])
(out/'formats.patch').write_text(''.join(delta))
delta.clear()
adjust('sde/sde_vm_common.c',[('__mem_sort_cmp(void *priv, const struct list_head *a, const struct list_head *b)','__mem_sort_cmp(void *priv, struct list_head *a, struct list_head *b)')])
(out/'list-sort.patch').write_text(''.join(delta))
for filename in ('linux/soc/qcom/llcc-qcom.h','soc/qcom/rpmh.h'):
    target=out/'vendor-include'/filename
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy(Path('sources/b4q-dp-headers/include')/filename,target)
delta.clear()
adjust('sde_dbg.c',[(func+'(void *priv, const struct list_head *a,\n\t\tconst struct list_head *b)',func+'(void *priv, struct list_head *a,\n\t\tstruct list_head *b)') for func in ('_sde_dump_reg_range_cmp','_sde_dump_blk_phys_addr_cmp')])
# All KGSL references here are in upstream's unconditional #if 0 block.
adjust('sde/sde_plane.c',[('#include "../../../../drivers/gpu/msm/kgsl_device.h"','/* KGSL is only referenced inside #if 0 below. */')])
(out/'other-compat.patch').write_text(''.join(delta))
delta.clear()
for name,count in (('sde_crtc.c',1),('sde_hw_catalog.c',4)):
    path='sde/'+name
    original=(src/msm/path).read_text()
    assert original.count('of_fdt_get_ddrtype()')==count
    new=original.replace('of_fdt_get_ddrtype()', 'b4q_offline_ddr_type()')
    idx=new.index('#include ')
    new=new[:idx]+'#include "ddr-compat.h"\n'+new[idx:]
    rel=str(msm/path)
    delta.extend(difflib.unified_diff(original.splitlines(True),new.splitlines(True),'a/'+rel,'b/'+rel))
    (src/rel).write_text(new)
(out/'ddr.patch').write_text(''.join(delta))
shutil.copytree('sources/b4q-dp-extra/kernel_platform',src/'kernel_platform',dirs_exist_ok=True)
shutil.copy('external-display/ddr-compat.h',src/msm/'sde')
