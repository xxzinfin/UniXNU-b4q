// Minimal interfaces for the standalone XNU PE device-tree translation unit.
// Unused iterator allocation APIs intentionally have no definitions at link time.
#pragma once
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>
#define __APPLE_API_PRIVATE 1
typedef uintptr_t vm_offset_t;
typedef size_t vm_size_t;
#define SECURITY_READ_ONLY_LATE(t) t
#define os_add3_overflow(a,b,c,out) (__builtin_add_overflow((a),(b),(out)) || __builtin_add_overflow(*(out),(c),(out)))
void panic(const char *,...) __attribute__((noreturn));
void *unused_alloc(size_t);
void unused_free(void *);
#define kalloc_type(type,flag) unused_alloc(sizeof(type))
#define kfree_type(type,p) unused_free(p)
int strncmp(const char *,const char *,size_t);
