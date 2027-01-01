"""Use only the freestanding portion of the pinned upstream loader, like its parser tests."""
from pathlib import Path
from subprocess import check_output
root = Path(__file__).resolve().parents[1]
for dep in ('phase4/deps.lock','sources.lock'):
    for line in (root/dep).read_text().splitlines():
        name,sha,_=line.split()
        if name not in {'DarwinBoot','dtc','ios-b4q'}: continue
        cmd=['git','-C',str(root/'sources'/name)]
        if check_output(cmd+['rev-parse','HEAD'],text=True).strip()!=sha or check_output(cmd+['status','--porcelain','-uno']):
            raise RuntimeError('Changed upstream checkout: '+name)
source=(root/'sources/DarwinBoot/DarwinBootPkg/Driver/DarwinBoot.c').read_text()
def section(start,end):
    i=source.index(start)
    return source[i:source.index(end,i)]
result = ("// SPDX-License-Identifier: BSD-2-Clause-Patent\n"
          "// Generated from UniXNU/DarwinBoot. See sources/DarwinBoot/LICENSE.\n"
          +section('#define WINDOW_SIZE','STATIC EFI_HANDLE')
          +section('STATIC\nEFI_STATUS\nParseKernelHeader','STATIC\nEFI_STATUS\nGetMap')
          +section('STATIC\nVOID\nPlaceImage','// The table for free memory outside'))
(root/'build/phase4/darwin.inc').write_text(result)
