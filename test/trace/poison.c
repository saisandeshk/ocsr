// Loaded into a program that test/trace/against-gdb.ts runs under gdb, so that memory nobody has written can be told
// apart: fresh blocks of the heap and the unused stack are filled with one byte. The recorder's run loads it too, where
// it does nothing: so everything lies at the same addresses in both.
#define _GNU_SOURCE
#include <alloca.h>
#include <dlfcn.h>
#include <malloc.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>
#include "../../native/log.h"

enum { POISON = 0xA5 };
static int blocks;   // malloc is the system's. A program may bring its own, and knows how large those are.
extern void *ours(size_t) __attribute__((alias("malloc"), copy(malloc), visibility("hidden")));
#define NEXT(name) static __typeof__(name) *next; if (!next) next = dlsym(RTLD_NEXT, #name)

// To the end of the room a block has, so that it is known what is new when the block grows in place.
static void fill(char *p, size_t from) { if (blocks && p) { const size_t n = malloc_usable_size(p); if (n > from) __builtin___memset_chk(p + from, POISON, n - from, -1); } }

void *malloc(size_t n) { NEXT(malloc); void *p = next(n); fill(p, 0); return p; }
void *realloc(void *old, size_t n) { NEXT(realloc); const size_t had = old ? malloc_usable_size(old) : 0; void *p = next(old, n); fill(p, had); return p; }
void *aligned_alloc(size_t a, size_t n) { NEXT(aligned_alloc); void *p = next(a, n); fill(p, 0); return p; }
void *memalign(size_t a, size_t n) { NEXT(memalign); void *p = next(a, n); fill(p, 0); return p; }
void *_Znwm(size_t n) { NEXT(_Znwm); void *p = next(n); fill(p, 0); return p; }   // new and new[]
void *_Znam(size_t n) { NEXT(_Znam); void *p = next(n); fill(p, 0); return p; }
// The shim asks malloc for it only when it is the first to define one, and here this library is.
void *_ZnwmSt11align_val_t(size_t n, size_t a) { NEXT(_ZnwmSt11align_val_t); return blocks ? memalign(a, n + !n) : next(n, a); }
void *_ZnamSt11align_val_t(size_t n, size_t a) { NEXT(_ZnamSt11align_val_t); return blocks ? memalign(a, n + !n) : next(n, a); }
int posix_memalign(void **out, size_t a, size_t n) { NEXT(posix_memalign); const int e = next(out, a, n); if (!e) fill(*out, 0); return e; }

// Rust shuffles its tables by it. The same in every run, or nothing in them could be compared.
ssize_t getrandom(void *b, size_t n, unsigned flags) { (void)flags; memset(b, 7, n); return n; }

static __attribute__((noinline)) void fill_stack(void) { volatile char *p = alloca(4 << 20); for (int i = 0; i < 4 << 20; i++) p[i] = (char)POISON; }
__attribute__((constructor)) static void begin(void) {
    const char *s = getenv("OCSR_POISON"); if (!s || *s != '1') return; blocks = dlsym(RTLD_DEFAULT, "malloc") == ours;
    // The shim could not open its log, and what is mapped later must not move because of that. gdb leaves files open.
    mmap(NULL, sizeof(log_t), PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0); close_range(3, 899, 0); fill_stack();
}
