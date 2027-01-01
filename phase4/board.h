#pragma once
#include <Base.h>
typedef struct { UINT64 start, size; } Span;
typedef struct {
    Span initrd, framebuffer, loader, fdt;
    UINT64 floor, ceiling, payload_size;
    int simulation, plan_only;
} Board;
static inline int valid(Span a) { return a.size && a.start <= UINT64_MAX-a.size; }
static inline int overlap(Span a,Span b) {
    return a.start<b.start+b.size && b.start<a.start+a.size;
}
const char *board_read(Board *, const void *, size_t, Span, int);
int window_clear(const Board *, const void *, Span);
