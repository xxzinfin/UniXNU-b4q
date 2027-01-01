// Compare the two projects' actual structures on the target ABI, not host offsets.
#include <BootArgs.h>
#include <pexpert/arm64/boot.h>
#define SAME(d,x) \
    _Static_assert(offsetof(DARWIN_BOOT_ARGS,d)==offsetof(boot_args,x), "offset " #x); \
    _Static_assert(sizeof(((DARWIN_BOOT_ARGS *)0)->d)==sizeof(((boot_args *)0)->x), "size " #x)
_Static_assert(sizeof(DARWIN_BOOT_ARGS)==sizeof(boot_args),"boot_args size");
_Static_assert(_Alignof(DARWIN_BOOT_ARGS)==_Alignof(boot_args),"boot_args alignment");
_Static_assert(kBootArgsRevision2==2 && kBootArgsVersion2==2,"boot_args version");
SAME(Revision,Revision);
SAME(Version,Version);
SAME(VirtualBase,virtBase);
SAME(PhysicalBase,physBase);
SAME(MemorySize,memSize);
SAME(TopOfKernelData,topOfKernelData);
SAME(Video,Video);
SAME(Video[0],Video.v_baseAddr);
SAME(Video[1],Video.v_display);
SAME(Video[2],Video.v_rowBytes);
SAME(Video[3],Video.v_width);
SAME(Video[4],Video.v_height);
SAME(Video[5],Video.v_depth);
SAME(MachineType,machineType);
SAME(DeviceTree,deviceTreeP);
SAME(DeviceTreeLength,deviceTreeLength);
SAME(CommandLine,CommandLine);
SAME(BootFlags,bootFlags);
SAME(MemorySizeActual,memSizeActual);
