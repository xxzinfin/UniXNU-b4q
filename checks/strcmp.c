// Clang may lower ufs.c's __builtin_strcmp to a libc call. No libc in an ELF shim.
int strcmp(const char *a, const char *b) {
    while (*a && *a == *b) { ++a; ++b; }
    return (unsigned char)*a - (unsigned char)*b;
}
