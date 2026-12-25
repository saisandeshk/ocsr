// Loaded into the program being recorded. It keeps a log, in memory shared with the recorder, of what the heap
// functions did and of what library functions wrote, because a zero written over a zero changes nothing one could
// see from outside. It also makes output appear when it is printed instead of when a buffer happens to fill.
#define _GNU_SOURCE
#undef _FORTIFY_SOURCE   // some compilers turn it on, and the headers then define functions this file defines
#include <dlfcn.h>
#include <errno.h>
#include <malloc.h>
#include <pthread.h>
#include <signal.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <unistd.h>
#include "log.h"

// glibc's own names for these, so nothing has to be looked up before the first call.
extern void *__libc_malloc(size_t), *__libc_calloc(size_t, size_t), *__libc_realloc(void *, size_t), *__libc_memalign(size_t, size_t), *__mempcpy(void *, const void *, size_t); extern void __libc_free(void *);
#define __mmap(at, n, prot, flags, fd, off) (void *)syscall(SYS_mmap, at, n, prot, flags, fd, off)
#define CALLER ((uint64_t)__builtin_return_address(0))
#define HOOK __attribute__((visibility("default")))

static log_t *shared;

// The recorder empties the log at every stop. A library call that fills it alone asks for one.
static void wait_for_room(void) { __atomic_store_n(&shared->full, 1, __ATOMIC_RELEASE); raise(SIGTRAP); }
static entry_t *place(void) {
    const uint64_t n = __atomic_fetch_add(&shared->written, 1, __ATOMIC_ACQ_REL);
    while (n - __atomic_load_n(&shared->read, __ATOMIC_ACQUIRE) >= LOG_SIZE) wait_for_room();
    return &shared->entry[n % LOG_SIZE];
}
static void note(uint32_t op, const void *at, uint64_t size, uint64_t more) {
    if (!shared) return;
    entry_t *e = place(); e->at = (uint64_t)at; e->size = size; e->more = more; e->held = 0; __atomic_store_n(&e->op, op, __ATOMIC_RELEASE);
}

/* ── The heap ────────────────────────────────────────────────────────────── */

// How much of a new block may hold what others left there, malloc itself among them. Above `touched` the heap is new.
static size_t leftover(const char *p, size_t n) {
    static uint64_t touched; const uint64_t at = (uint64_t)p, head = ((const uint64_t *)p)[-1], end = at + (head & ~7UL);
    if (head & 2) return 0;                         // a mapping of its own
    size_t old = n < 4096 ? n : 4096;               // another thread's heap: the beginning is where malloc writes
    if (!(head & 4)) { old = touched <= at ? 0 : n < touched - at ? n : touched - at; if (end > touched) touched = end; }
    return old < 64 << 10 ? old : 64 << 10;
}
// The recorder gets a copy of that, or it would take it for something the program has stored. The first `own` bytes
// are the program's: they were there before realloc made the block larger, or have just been filled.
static void allocated(void *p, size_t size, uint64_t caller, size_t own) {
    if (!shared) return;
    size_t held = leftover(p, size); held = held > own ? held - own : 0; const char *from = (char *)p + own;
    entry_t *e = place(); e->at = (uint64_t)p; e->size = size; e->more = caller; e->from = (uint64_t)from; e->held = held;
    if (held) {
        const uint64_t at = e->kept = __atomic_fetch_add(&shared->kept_written, held, __ATOMIC_ACQ_REL); const size_t start = at % KEPT_SIZE, first = held < KEPT_SIZE - start ? held : KEPT_SIZE - start;
        while (at + held - __atomic_load_n(&shared->kept_read, __ATOMIC_ACQUIRE) > KEPT_SIZE) wait_for_room();
        __mempcpy(shared->kept + start, from, first); __mempcpy(shared->kept, from + first, held - first);
    }
    __atomic_store_n(&e->op, LOG_ALLOC, __ATOMIC_RELEASE);
}
static void filled(void *p, size_t size, uint64_t caller) { allocated(p, size, caller, size); note(LOG_WROTE, p, size, 0); }

HOOK void *malloc(size_t n) { void *p = __libc_malloc(n); if (p) allocated(p, n, CALLER, 0); return p; }
HOOK void *calloc(size_t n, size_t m) { void *p = __libc_calloc(n, m); if (p) filled(p, n * m, CALLER); return p; }
HOOK void free(void *p) { const int e = errno; if (p) note(LOG_FREE, p, 0, CALLER); __libc_free(p); errno = e; }
static void *resize(void *old, size_t n, uint64_t caller) {
    const size_t before = old ? malloc_usable_size(old) : 0; void *p = __libc_realloc(old, n);
    if (p) { allocated(p, n, caller, p != old ? 0 : before < n ? before : n); if (old) note(LOG_MOVED, p, n, (uint64_t)old); } else if (old && !n) note(LOG_FREE, old, 0, caller);
    return p;
}
HOOK void *realloc(void *old, size_t n) { return resize(old, n, CALLER); }
HOOK void *reallocarray(void *old, size_t n, size_t m) { size_t all; if (__builtin_mul_overflow(n, m, &all)) { errno = ENOMEM; return NULL; } return resize(old, all, CALLER); }
HOOK void *memalign(size_t a, size_t n) { void *p = __libc_memalign(a, n); if (p) allocated(p, n, CALLER, 0); return p; }
HOOK void *aligned_alloc(size_t a, size_t n) { void *p = __libc_memalign(a, n); if (p) allocated(p, n, CALLER, 0); return p; }
HOOK int posix_memalign(void **out, size_t a, size_t n) { if (a % sizeof(void *) || !a || a & (a - 1)) return EINVAL; void *p = __libc_memalign(a, n); if (!p) return ENOMEM; allocated(p, n, CALLER, 0); *out = p; note(LOG_WROTE, out, sizeof p, 0); return 0; }
// A copy of a text, and what `new` makes, belong to the line that asked for them, though a library calls malloc for it.
static char *copy_of(const char *s, size_t n, uint64_t caller) { char *p = __libc_malloc(n + 1); if (p) { __mempcpy(p, s, n); p[n] = 0; filled(p, n + 1, caller); } return p; }
HOOK char *strdup(const char *s) { return copy_of(s, strlen(s), CALLER); }
HOOK char *__strdup(const char *s) { return copy_of(s, strlen(s), CALLER); }
HOOK char *strndup(const char *s, size_t most) { return copy_of(s, strnlen(s, most), CALLER); }
#define NEW(name, params, args, got) HOOK void *name params { void *p = got; if (!p) return ((void *(*) params)dlsym(RTLD_NEXT, #name)) args; allocated(p, n, CALLER, 0); return p; }   // the library's own knows how to fail
NEW(_Znwm, (size_t n), (n), __libc_malloc(n + !n))
NEW(_Znam, (size_t n), (n), __libc_malloc(n + !n))
NEW(_ZnwmSt11align_val_t, (size_t n, size_t a), (n, a), __libc_memalign(a, n + !n))
NEW(_ZnamSt11align_val_t, (size_t n, size_t a), (n, a), __libc_memalign(a, n + !n))
HOOK void *mmap(void *at, size_t n, int prot, int flags, int fd, off_t off) { void *p = __mmap(at, n, prot, flags, fd, off); if (p != MAP_FAILED && prot & PROT_READ) note(LOG_MAP, p, n, CALLER); return p; }
HOOK void *mmap64(void *at, size_t n, int prot, int flags, int fd, off_t off) { return mmap(at, n, prot, flags, fd, off); }
HOOK void *mremap(void *p, size_t n, size_t more, int flags, ...) {
    va_list l; va_start(l, flags); void *to = va_arg(l, void *), *q = (void *)syscall(SYS_mremap, p, n, more, flags, to); va_end(l);
    if (q != MAP_FAILED) { note(LOG_UNMAP, p, n, 0); note(LOG_MAP, q, more, CALLER); }
    return q;
}
HOOK int munmap(void *p, size_t n) { note(LOG_UNMAP, p, n, 0); return syscall(SYS_munmap, p, n); }

#include "library.h"

static void forked(void) { shared = NULL; }   // a child has its own memory, but would write into our log

__attribute__((constructor)) static void begin(void) {
    const char *fd = getenv("OCSR_TRACE_LOG"); if (!fd) return;
    const int n = atoi(fd); void *p = __mmap(NULL, sizeof(log_t), PROT_READ | PROT_WRITE, MAP_SHARED, n, 0); close(n);
    // The program must find its surroundings as they would be without us.
    const char *before = getenv("OCSR_TRACE_PRELOAD"); if (before && *before) setenv("LD_PRELOAD", before, 1); else unsetenv("LD_PRELOAD");
    unsetenv("OCSR_TRACE_LOG"); unsetenv("OCSR_TRACE_PRELOAD"); setvbuf(stdout, NULL, _IONBF, 0);
    if (p != MAP_FAILED) { __atomic_store_n(&shared, p, __ATOMIC_RELEASE); pthread_atfork(NULL, NULL, forked); }
}
