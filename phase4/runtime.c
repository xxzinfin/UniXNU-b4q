#include <string.h>
#include <stdint.h>
void *memcpy(void *dst,const void *src,size_t n) {
    uint8_t *d=dst; const uint8_t *s=src;
    while(n--) *d++=*s++;
    return dst;
}
void *memmove(void *dst,const void *src,size_t n) {
    if ((uintptr_t)dst <= (uintptr_t)src) return memcpy(dst,src,n);
    uint8_t *d=dst; const uint8_t *s=src;
    while(n) { n--; d[n]=s[n]; }
    return dst;
}
void *memset(void *dst,int c,size_t n) {
    uint8_t *d=dst;
    while(n--) *d++=(uint8_t)c;
    return dst;
}
int memcmp(const void *a,const void *b,size_t n) {
    const uint8_t *x=a,*y=b;
    while(n--) { if (*x!=*y) return *x-*y; x++; y++; }
    return 0;
}
void *memchr(const void *s,int c,size_t n) {
    const uint8_t *p=s;
    while(n--) { if (*p==(uint8_t)c) return (void *)p; p++; }
    return NULL;
}
size_t strnlen(const char *s,size_t max) {
    size_t n=0; while(n<max && s[n]) n++; return n;
}
size_t strlen(const char *s) { return strnlen(s,SIZE_MAX); }
char *strrchr(const char *s,int c) {
    char *p=NULL; do { if (*s==(char)c) p=(char *)s; } while (*s++);
    return p;
}
