#pragma once
#include "board.h"
#include <BootArgs.h>
typedef struct {
    DARWIN_BOOT_ARGS args;
    UINT64 arg_pa, entry_pa, bytes;
} Result;
const char *prepare(const Board *,const void *,const uint8_t *,size_t,Result *,void *,size_t);
