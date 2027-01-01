#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>
typedef uint8_t UINT8;
typedef uint16_t UINT16;
typedef uint32_t UINT32;
typedef uint64_t UINT64;
typedef size_t UINTN;
typedef int EFI_STATUS;
typedef int BOOLEAN;
typedef char CHAR8;
typedef void VOID;
#define STATIC static
#define CONST const
#define STATIC_ASSERT _Static_assert
#define OFFSET_OF __builtin_offsetof
#define TRUE 1
#define FALSE 0
#define EFI_SUCCESS 0
#define EFI_LOAD_ERROR 1
#define EFI_UNSUPPORTED 3
#define EFI_ERROR(x) ((x)!=0)
#define EFI_PAGE_SIZE 4096ULL
#define EFI_PAGE_MASK 4095
#define MAX_UINT64 UINT64_MAX
#define MAX_UINTN SIZE_MAX
#define SIZE_16KB 0x4000ULL
#define SIZE_2MB 0x200000ULL
#define SIZE_32MB 0x2000000ULL
#define SIZE_256MB 0x10000000ULL
#define DARWIN_INPUT_COUNT 2
#define DARWIN_INPUT_RECORD_SIZE 32
#define MAX(x,y) ((x)>(y)?(x):(y))
#define MIN(x,y) ((x)<(y)?(x):(y))
#define ALIGN_VALUE(x,a) (((x)+(a)-1)&~((UINT64)(a)-1))
#define CopyMem memcpy
#define CompareMem memcmp
#define ZeroMem(p,n) memset(p,0,n)
#define AsciiStrCmp strcmp
#define ScanMem8(p,n,c) memchr(p,c,n)
static inline int IsZeroBuffer(const uint8_t *p,size_t n) {
    while(n--) if (*p++) return 0;
    return 1;
}
static inline UINT32 U32(const void *src){ UINT32 n; memcpy(&n,src,4); return n; }
static inline UINT64 U64(const void *src){ UINT64 n; memcpy(&n,src,8); return n; }
#define ReadUnaligned32 U32
#define ReadUnaligned64 U64
