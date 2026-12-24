// Loaded into the program being recorded. It keeps a log, in memory shared with the recorder, of what the heap
// functions did and of what library functions wrote, because a zero written over a zero changes nothing one could
// see from outside. It also makes output appear when it is printed instead of when a buffer happens to fill.
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <pthread.h>
#include <signal.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <unistd.h>
#include "log.h"

// glibc's own names for these, so nothing has to be looked up before the first call.
extern void *__libc_malloc(size_t), *__libc_calloc(size_t, size_t), *__libc_realloc(void *, size_t), *__libc_memalign(size_t, size_t); extern void __libc_free(void *);
extern void *__memcpy_chk(void *, const void *, size_t, size_t), *__memmove_chk(void *, const void *, size_t, size_t), *__memset_chk(void *, int, size_t, size_t);
extern char *__strcpy_chk(char *, const char *, size_t), *__strncpy_chk(char *, const char *, size_t, size_t), *__fgets_chk(char *, size_t, int, FILE *);
extern size_t __fread_chk(void *, size_t, size_t, size_t, FILE *); extern ssize_t __read_chk(int, void *, size_t, size_t);
#define __mmap(at, n, prot, flags, fd, off) (void *)syscall(SYS_mmap, at, n, prot, flags, fd, off)

static log_t *shared;

static void note(uint32_t op, const void *at, uint64_t size, uint64_t more) {
    if (!shared) return;
    const uint64_t n = __atomic_fetch_add(&shared->written, 1, __ATOMIC_ACQ_REL);
    // The recorder empties the log at every stop. A library call that fills it alone asks for one.
    while (n - __atomic_load_n(&shared->read, __ATOMIC_ACQUIRE) >= LOG_SIZE) { __atomic_store_n(&shared->full, 1, __ATOMIC_RELEASE); raise(SIGTRAP); }
    entry_t *e = &shared->entry[n % LOG_SIZE]; e->at = (uint64_t)at; e->size = size; e->more = more; __atomic_store_n(&e->op, op, __ATOMIC_RELEASE);
}
#define CALLER ((uint64_t)__builtin_return_address(0))
#define HOOK __attribute__((visibility("default")))

HOOK void *malloc(size_t n) { void *p = __libc_malloc(n); if (p) note(LOG_ALLOC, p, n, CALLER); return p; }
HOOK void *calloc(size_t n, size_t m) { void *p = __libc_calloc(n, m); if (p) { note(LOG_ALLOC, p, n * m, CALLER); note(LOG_WROTE, p, n * m, 0); } return p; }
HOOK void free(void *p) { const int e = errno; if (p) note(LOG_FREE, p, 0, CALLER); __libc_free(p); errno = e; }
HOOK void *realloc(void *old, size_t n) {
    void *p = __libc_realloc(old, n);
    if (p) { note(LOG_ALLOC, p, n, CALLER); if (old) note(LOG_MOVED, p, n, (uint64_t)old); } else if (old && !n) note(LOG_FREE, old, 0, CALLER);
    return p;
}
HOOK void *reallocarray(void *old, size_t n, size_t m) { size_t all; if (__builtin_mul_overflow(n, m, &all)) { errno = ENOMEM; return NULL; } return realloc(old, all); }
HOOK void *memalign(size_t a, size_t n) { void *p = __libc_memalign(a, n); if (p) note(LOG_ALLOC, p, n, CALLER); return p; }
HOOK void *aligned_alloc(size_t a, size_t n) { void *p = __libc_memalign(a, n); if (p) note(LOG_ALLOC, p, n, CALLER); return p; }
HOOK int posix_memalign(void **out, size_t a, size_t n) { if (a % sizeof(void *) || !a || a & (a - 1)) return EINVAL; void *p = __libc_memalign(a, n); if (!p) return ENOMEM; note(LOG_ALLOC, p, n, CALLER); *out = p; return 0; }
// A copy of a text, and what `new` makes, belong to the line that asked for them, though a library calls malloc for it.
HOOK char *strdup(const char *s) { const size_t n = strlen(s) + 1; char *p = __libc_malloc(n); if (!p) return NULL; note(LOG_ALLOC, p, n, CALLER); note(LOG_WROTE, p, n, 0); return __memcpy_chk(p, s, n, -1); }
HOOK char *strndup(const char *s, size_t most) { const size_t n = strnlen(s, most); char *p = __libc_malloc(n + 1); if (!p) return NULL; note(LOG_ALLOC, p, n + 1, CALLER); note(LOG_WROTE, p, n + 1, 0); __memcpy_chk(p, s, n, -1); p[n] = 0; return p; }
#define NEW(name) HOOK void *name(size_t n) { void *p = __libc_malloc(n + !n); if (!p) return ((void *(*)(size_t))dlsym(RTLD_NEXT, #name))(n); note(LOG_ALLOC, p, n, CALLER); return p; }   // the library's own knows how to fail
NEW(_Znwm) NEW(_Znam)
HOOK void *mmap(void *at, size_t n, int prot, int flags, int fd, off_t off) { void *p = __mmap(at, n, prot, flags, fd, off); if (p != MAP_FAILED && prot & PROT_READ) note(LOG_MAP, p, n, CALLER); return p; }
HOOK void *mmap64(void *at, size_t n, int prot, int flags, int fd, off_t off) { return mmap(at, n, prot, flags, fd, off); }
HOOK int munmap(void *p, size_t n) { note(LOG_UNMAP, p, n, 0); return syscall(SYS_munmap, p, n); }

HOOK void *memset(void *d, int c, size_t n) { note(LOG_WROTE, d, n, 0); return __memset_chk(d, c, n, -1); }
HOOK void *memcpy(void *d, const void *s, size_t n) { note(LOG_WROTE, d, n, 0); return __memcpy_chk(d, s, n, -1); }
HOOK void *memmove(void *d, const void *s, size_t n) { note(LOG_WROTE, d, n, 0); return __memmove_chk(d, s, n, -1); }
HOOK char *strcpy(char *d, const char *s) { char *r = __strcpy_chk(d, s, -1); note(LOG_WROTE, d, strlen(d) + 1, 0); return r; }
HOOK char *strncpy(char *d, const char *s, size_t n) { note(LOG_WROTE, d, n, 0); return __strncpy_chk(d, s, n, -1); }
HOOK char *fgets(char *d, int n, FILE *f) { char *r = __fgets_chk(d, -1, n, f); if (r) note(LOG_WROTE, d, strlen(d) + 1, 0); return r; }
HOOK size_t fread(void *d, size_t size, size_t n, FILE *f) { const size_t got = __fread_chk(d, -1, size, n, f); if (got) note(LOG_WROTE, d, got * size, 0); return got; }
HOOK ssize_t read(int fd, void *d, size_t n) { const ssize_t got = __read_chk(fd, d, n, -1); if (got > 0) { const int e = errno; note(LOG_WROTE, d, got, 0); errno = e; } return got; }

// scanf writes through the pointers it is given: as many as it converted, each as wide as its conversion says.
static void scanned(const char *f, va_list ap, int got) {
    while (got > 0 && *f) {
        if (*f++ != '%') continue;
        if (*f == '%') { f++; continue; }
        const int skip = *f == '*' ? f++, 1 : 0; int size = 4; while (*f >= '0' && *f <= '9') f++;
        if (*f == 'h') { size = 2; if (*++f == 'h') size = 1, f++; } else if (*f == 'l') { size = 8; if (*++f == 'l') f++; } else if (*f == 'L') size = 16, f++; else if (*f == 'j' || *f == 'z' || *f == 't') size = 8, f++; else if (*f == 'm') size = 8, f++;
        if (*f == '[') { f += f[1] == '^' ? 2 : 1; if (*f == ']') f++; while (*f && *f != ']') f++; size = 1; } else if (*f == 's' || *f == 'c') size = 1; else if (*f == 'p') size = 8;
        const char kind = *f; if (*f) f++;
        if (skip) continue;
        void *p = va_arg(ap, void *); note(LOG_WROTE, p, size, 0); if (kind != 'n') got--;
    }
}
#define SCAN(name, real, head, ...) extern __attribute__((weak)) int real(__VA_ARGS__, const char *, va_list); HOOK int name head { va_list a, b; va_start(a, f); va_copy(b, a); const int got = real(FIRST, f, a); scanned(f, b, got); va_end(a); va_end(b); return got; }
#define FIRST stdin
SCAN(__isoc99_scanf, __isoc99_vfscanf, (const char *f, ...), FILE *) SCAN(__isoc23_scanf, __isoc23_vfscanf, (const char *f, ...), FILE *)
#undef FIRST
#define FIRST s
SCAN(__isoc99_fscanf, __isoc99_vfscanf, (FILE *s, const char *f, ...), FILE *) SCAN(__isoc23_fscanf, __isoc23_vfscanf, (FILE *s, const char *f, ...), FILE *)
SCAN(__isoc99_sscanf, __isoc99_vsscanf, (const char *s, const char *f, ...), const char *) SCAN(__isoc23_sscanf, __isoc23_vsscanf, (const char *s, const char *f, ...), const char *)

static void forked(void) { shared = NULL; }   // a child has its own memory, but would write into our log

__attribute__((constructor)) static void begin(void) {
    const char *fd = getenv("OCSR_TRACE_LOG"); if (!fd) return;
    const int n = atoi(fd); void *p = __mmap(NULL, sizeof(log_t), PROT_READ | PROT_WRITE, MAP_SHARED, n, 0); close(n);
    // The program must find its surroundings as they would be without us.
    const char *before = getenv("OCSR_TRACE_PRELOAD"); if (before && *before) setenv("LD_PRELOAD", before, 1); else unsetenv("LD_PRELOAD");
    unsetenv("OCSR_TRACE_LOG"); unsetenv("OCSR_TRACE_PRELOAD"); setvbuf(stdout, NULL, _IONBF, 0);
    if (p != MAP_FAILED) { __atomic_store_n(&shared, p, __ATOMIC_RELEASE); pthread_atfork(NULL, NULL, forked); }
}
