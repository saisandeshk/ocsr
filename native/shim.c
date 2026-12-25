// Loaded into the program being recorded. It keeps a log, in memory shared with the recorder, of what the heap
// functions did and of what library functions wrote, because a zero written over a zero changes nothing one could
// see from outside. It also makes stdout wait for the end of a line, and no longer, as it does at a terminal.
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
extern char *__curbrk __attribute__((weak)); extern void *__libc_malloc(size_t), *__libc_calloc(size_t, size_t), *__libc_realloc(void *, size_t), *__libc_memalign(size_t, size_t), *__mempcpy(void *, const void *, size_t); extern void __libc_free(void *);
#define __mmap(at, n, prot, flags, fd, off) (void *)syscall(SYS_mmap, at, n, prot, flags, fd, off)
#define CALLER ((uint64_t)__builtin_return_address(0))
#define HOOK __attribute__((visibility("default")))

static log_t *shared; static uint32_t own_pid;
// Two processes may write into the log until one of them is recorded. Then it is that one's alone.
static bool logged(void) {
    const uint32_t owner = shared ? __atomic_load_n(&shared->owner, __ATOMIC_ACQUIRE) : 0; if (owner && owner != own_pid) shared = NULL;
    return shared;
}

// The recorder empties the log at every stop. A library call that fills it alone asks for one.
static void wait_for_room(void) { __atomic_store_n(&shared->full, 1, __ATOMIC_RELEASE); raise(SIGTRAP); }
static entry_t *place(void) {
    const uint64_t n = __atomic_fetch_add(&shared->written, 1, __ATOMIC_ACQ_REL);
    while (n - __atomic_load_n(&shared->read, __ATOMIC_ACQUIRE) >= LOG_SIZE) wait_for_room();
    return &shared->entry[n % LOG_SIZE];
}
static void note(uint32_t op, const void *at, uint64_t size, uint64_t more) {
    if (!logged()) return;
    entry_t *e = place(); e->at = (uint64_t)at; e->size = size; e->more = more; e->held = 0; __atomic_store_n(&e->op, op, __ATOMIC_RELEASE);
}

/* ── The heap ────────────────────────────────────────────────────────────── */

// How much of a new block may hold what others left there, malloc itself among them. Above `touched` the heap is new.
static uint64_t touched;
static size_t leftover(const char *p, size_t n) {
    const uint64_t at = (uint64_t)p, head = ((const uint64_t *)p)[-1], end = at + (head & ~7UL);
    if (head & 2) return 0;                         // a mapping of its own
    size_t old = n < 4096 ? n : 4096;               // another thread's heap: the beginning is where malloc writes
    if (!(head & 4)) { old = touched <= at ? 0 : n < touched - at ? n : touched - at; if (end > touched) touched = end; }
    return old < 64 << 10 ? old : 64 << 10;
}
// The recorder gets a copy of that, or it would take it for something the program has stored. The first `own` bytes
// are the program's: they were there before realloc made the block larger, or have just been filled.
static void given(void *p, size_t size, uint64_t caller, size_t own, size_t held) {
    if (!logged()) return;
    held = held > own ? held - own : 0; const char *from = (char *)p + own;
    entry_t *e = place(); e->at = (uint64_t)p; e->size = size; e->more = caller; e->from = (uint64_t)from; e->held = held;
    if (held) {
        const uint64_t at = e->kept = __atomic_fetch_add(&shared->kept_written, held, __ATOMIC_ACQ_REL); const size_t start = at % KEPT_SIZE, first = held < KEPT_SIZE - start ? held : KEPT_SIZE - start;
        while (at + held - __atomic_load_n(&shared->kept_read, __ATOMIC_ACQUIRE) > KEPT_SIZE) wait_for_room();
        __mempcpy(shared->kept + start, from, first); __mempcpy(shared->kept, from + first, held - first);
    }
    __atomic_store_n(&e->op, LOG_ALLOC, __ATOMIC_RELEASE);
}
static void allocated(void *p, size_t size, uint64_t caller, size_t own) { given(p, size, caller, own, shared ? leftover(p, size) : 0); }
static void filled(void *p, size_t size, uint64_t caller) { allocated(p, size, caller, size); note(LOG_WROTE, p, size, 0); }

HOOK void *malloc(size_t n) { void *p = __libc_malloc(n); if (p) allocated(p, n, CALLER, 0); return p; }
HOOK void *calloc(size_t n, size_t m) { void *p = __libc_calloc(n, m); if (p) filled(p, n * m, CALLER); return p; }
// malloc gives back what is free at the end of the heap. When the heap grows again, that memory is new.
static void heap_end(void) {
    static char *end; if (!&__curbrk) return;
    if (__curbrk < end) { note(LOG_DROP, __curbrk, end - __curbrk, 0); if (touched > (uint64_t)__curbrk) touched = (uint64_t)__curbrk; }
    end = __curbrk;
}
HOOK void free(void *p) { const int e = errno; if (p) note(LOG_FREE, p, 0, CALLER); heap_end(); __libc_free(p); heap_end(); errno = e; }
static void *resize(void *old, size_t n, uint64_t caller) {
    const size_t before = old ? malloc_usable_size(old) : 0; heap_end(); void *p = __libc_realloc(old, n); heap_end();
    if (p) { allocated(p, n, caller, p != old ? 0 : before < n ? before : n); if (old) note(LOG_MOVED, p, n, (uint64_t)old); } else if (old && !n) note(LOG_FREE, old, 0, caller);
    return p;
}
HOOK void *realloc(void *old, size_t n) { return resize(old, n, CALLER); }
HOOK void *reallocarray(void *old, size_t n, size_t m) { size_t all; if (__builtin_mul_overflow(n, m, &all)) { errno = ENOMEM; return NULL; } return resize(old, all, CALLER); }
HOOK void *memalign(size_t a, size_t n) { void *p = __libc_memalign(a, n); if (p) allocated(p, n, CALLER, 0); return p; }
HOOK void *aligned_alloc(size_t a, size_t n) { void *p = __libc_memalign(a, n); if (p) allocated(p, n, CALLER, 0); return p; }
HOOK int posix_memalign(void **out, size_t a, size_t n) { if (a % sizeof(void *) || !a || a & (a - 1)) return EINVAL; void *p = __libc_memalign(a, n); if (!p) return ENOMEM; allocated(p, n, CALLER, 0); *out = p; note(LOG_WROTE, out, sizeof p, 0); return 0; }
// A program may bring a malloc of its own, and then a library's calls lead there too. The one of our tests (include/heap.h) says what it does.
static void *(*theirs)(size_t); static __thread uint64_t asked __attribute__((tls_model("initial-exec"))); extern void *ours(size_t) __attribute__((alias("malloc"), copy(malloc), visibility("hidden")));
HOOK void ocsr_heap(void *was, void *p, size_t n, size_t known, uint64_t caller) {
    if (asked) caller = asked, asked = 0;
    if (!p) { note(LOG_FREE, was, 0, caller); return; }
    given(p, n, caller, known, n < KEPT_SIZE / 2 ? n : KEPT_SIZE / 2); if (was) note(LOG_MOVED, p, n, (uint64_t)was); else if (known) note(LOG_WROTE, p, known, 0);
}
// A copy of a text, and what `new` makes, belong to the line that asked for them, though a library calls malloc for it.
static char *copy_of(const char *s, size_t n, uint64_t caller) {
    if (theirs) asked = caller;
    char *p = theirs ? theirs(n + 1) : __libc_malloc(n + 1); if (!p) return p;
    __mempcpy(p, s, n); p[n] = 0; if (theirs) note(LOG_WROTE, p, n + 1, 0); else filled(p, n + 1, caller);
    return p;
}
HOOK char *strdup(const char *s) { return copy_of(s, strlen(s), CALLER); }
HOOK char *__strdup(const char *s) { return copy_of(s, strlen(s), CALLER); }
HOOK char *strndup(const char *s, size_t most) { return copy_of(s, strnlen(s, most), CALLER); }
#define NEW(name, params, args, got) HOOK void *name params { void *p = theirs ? NULL : got; if (!p) { static void *(*own) params; if (!own) own = dlsym(RTLD_NEXT, #name); asked = CALLER; return own args; } allocated(p, n, CALLER, 0); return p; }   // the library's own knows how to fail
NEW(_Znwm, (size_t n), (n), __libc_malloc(n + !n))
NEW(_Znam, (size_t n), (n), __libc_malloc(n + !n))
NEW(_ZnwmSt11align_val_t, (size_t n, size_t a), (n, a), __libc_memalign(a, n + !n))
NEW(_ZnamSt11align_val_t, (size_t n, size_t a), (n, a), __libc_memalign(a, n + !n))

/* ── Memory from the system ──────────────────────────────────────────────── */

static size_t pages(size_t n) { return (n + 4095) & -4096UL; }
static void mapped(const void *p, size_t n, int what, uint64_t caller) { if (!logged()) return; entry_t *e = place(); e->at = (uint64_t)p; e->size = n; e->more = caller; e->from = what; e->held = 0; __atomic_store_n(&e->op, LOG_MAP, __ATOMIC_RELEASE); }
HOOK void *mmap(void *at, size_t n, int prot, int flags, int fd, off_t off) {
    void *p = __mmap(at, n, prot, flags, fd, off); if (p == MAP_FAILED) return p;
    if (prot & PROT_READ) mapped(p, n, (flags & MAP_ANONYMOUS ? 0 : MAP_IS_FILE) | ((flags & MAP_TYPE) == MAP_PRIVATE ? 0 : MAP_IS_SHARED), CALLER); else if (flags & MAP_FIXED) note(LOG_UNMAP, p, pages(n), 0);
    return p;
}
HOOK void *mmap64(void *at, size_t n, int prot, int flags, int fd, off_t off) { return mmap(at, n, prot, flags, fd, off); }
HOOK void *mremap(void *p, size_t n, size_t more, int flags, ...) {
    va_list l; va_start(l, flags); void *to = va_arg(l, void *), *q = (void *)syscall(SYS_mremap, p, n, more, flags, to); va_end(l);
    if (q != MAP_FAILED) { note(LOG_UNMAP, p, pages(n), 0); mapped(q, more, 0, CALLER); }
    return q;
}
HOOK int munmap(void *p, size_t n) { note(LOG_UNMAP, p, pages(n), 0); return syscall(SYS_munmap, p, n); }
// Memory may be reserved first and opened later.
HOOK int mprotect(void *p, size_t n, int prot) { const int r = syscall(SYS_mprotect, p, n, prot); if (!r && prot & PROT_READ) note(LOG_OPEN, p, pages(n), CALLER); return r; }
HOOK int madvise(void *p, size_t n, int how) { const int r = syscall(SYS_madvise, p, n, how); if (!r && how == MADV_DONTNEED) note(LOG_DROP, p, pages(n), 0); return r; }
static void break_moved(char *old, uint64_t caller) {
    if (__curbrk > old) mapped(old, __curbrk - old, MAP_IS_BREAK, caller); else if (__curbrk < old) note(LOG_UNMAP, __curbrk, old - __curbrk, 0);
}
extern void *__sbrk(intptr_t);
HOOK void *sbrk(intptr_t n) { char *old = __sbrk(n); if (old != (char *)-1 && n) break_moved(old, CALLER); return old; }
HOOK int brk(void *to) { char *old = __sbrk(0); if (__sbrk((char *)to - old) == (void *)-1) return -1; break_moved(old, CALLER); return 0; }

#include "library.h"

// A child has its own memory, but would write into our log. As long as nothing of the reader's has run, it may be the one that will.
static void forked(void) { if (shared && !shared->owner) own_pid = getpid(); else shared = NULL; }

__attribute__((constructor)) static void begin(void) {
    const char *fd = getenv("OCSR_TRACE_LOG"); if (!fd) return;
    const int n = atoi(fd); void *p = __mmap(NULL, sizeof(log_t), PROT_READ | PROT_WRITE, MAP_SHARED, n, 0); close(n);
    // The program must find its surroundings as they would be without us.
    const char *before = getenv("OCSR_TRACE_PRELOAD"); if (before && *before) setenv("LD_PRELOAD", before, 1); else unsetenv("LD_PRELOAD");
    unsetenv("OCSR_TRACE_LOG"); unsetenv("OCSR_TRACE_PRELOAD"); setvbuf(stdout, NULL, _IOLBF, 0);
    theirs = dlsym(RTLD_DEFAULT, "malloc"); if (theirs == ours) theirs = NULL;
    own_pid = getpid(); if (p != MAP_FAILED) { ((log_t *)p)->out = (uint64_t)&stdout; __atomic_store_n(&shared, p, __ATOMIC_RELEASE); pthread_atfork(NULL, NULL, forked); }
}
