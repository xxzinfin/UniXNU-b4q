"""Configure the copied ArmCpu driver for board bring-up without platform deep sleep."""
import sys
from pathlib import Path
path=Path(sys.argv[1])
src=path.read_text()
for cond in ('sleep == 1 && &arm64_platform_sleep_hook', 'psciIdle != 0 && &arm64_platform_idle_enter_hook'):
    assert src.count('if ('+cond)==1
    src=src.replace('if ('+cond,'if (false /* b4q: no platform power provider */ && '+cond)
# No deep idle without a registered platform provider. Keep CPU bring-up and timer handling.
a=src.index('{',src.index('boolean_t ArmCpu::psciIdleEnter ('))
b=src.index('\nvoid ArmCpu::psciIdleResume',a)
src=src[:a]+"""{
  // No idle transition until b4q has a matching platform power provider.
  return FALSE;
}
"""+src[b:]
path.write_text(src)
