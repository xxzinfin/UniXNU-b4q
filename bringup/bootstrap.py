"""Recompile only the provider registration unit into the experimental kernel."""
import json,os,subprocess as sp
from pathlib import Path
def register(out,d):
    src=out/'bootstrap'
    (src/'osfmk/prng').mkdir(parents=True,exist_ok=True)
    recipe=d/'osfmk/DEVELOPMENT/prng_random.o.json'
    record=json.loads(recipe.read_text().strip().rstrip(','))
    cmd=record['arguments']
    assert cmd[2].endswith('/osfmk/prng/prng_random.c') and cmd[4]=='prng_random.o'
    c=src/'osfmk/prng/prng_random.c'
    c.write_bytes(Path(cmd[2]).read_bytes())
    patch=Path('sources/UniXNU-core/patches/xnu-12377/source-corecrypto14-bootstrap.patch').resolve()
    sp.run(['patch','-f','-s','-p1','-i',patch],cwd=src,check=True)
    obj=src/'provider.o'
    cmd[2]=str(c)
    cmd[4]=str(obj)
    sp.run(cmd+['-DXNU_SOURCE_CORECRYPTO14=1'],cwd=record['directory'],check=True)
    filelist=(d/'link.filelist').read_text()
    prev=str(d/'osfmk/DEVELOPMENT/prng_random.o')
    assert filelist.count(prev)==1
    (src/'link.filelist').write_text(filelist.replace(prev,str(obj)))
    return src/'link.filelist'
if __name__=='__main__':
    from threads import out,d
    print(register(out,d))
