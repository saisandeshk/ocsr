/* heap.h: a heap that shows mistakes. Included once, after check.h, by tests about memory. It stands in for malloc,
   calloc, realloc, free and their aligned kin, in the reader's code and in the library alike.

   - New memory holds 0xA5 and freed memory 0xDD, so that nothing works by luck.
   - realloc always moves, so a pointer into the old block never works by luck either.
   - A write before or behind a block, a write into freed memory and a second free end the test with a sentence that says so.
   - heap.held is how many blocks are not freed yet and heap.bytes how large they are together, heap.taken how many were ever given.
   - heap.grants is how many requests are still granted before the heap has nothing left; -1 is no limit.
   - at_the_edge(bytes, n) is a copy of n bytes that ends where memory ends: to read or write one byte more is a crash. */
#ifndef HEAP_H
#define HEAP_H
#include <stdarg.h>
#include <sys/mman.h>

static struct { long held, taken, grants, bytes; } heap = { 0, 0, -1, 0 };

#ifdef __cplusplus
extern "C" {
#endif
extern void *__libc_malloc(size_t); extern void __libc_free(void *);
/* The time machine follows malloc. Under it this is there (native/shim.c), and hears of our blocks: what one replaces, where it is, how
   large, how much of it is known already, and who asked. */
extern void ocsr_heap(void *was, void *now, size_t size, size_t known, void *caller) __attribute__((weak));
static void *heap_tell(void *was, void *now, size_t size, size_t known, void *caller) { if (ocsr_heap && (was || now)) ocsr_heap(was, now, size, known, caller); return now; }
#define HEAP_CALLER __builtin_return_address(0)
struct heap_block { void *base; size_t size; uint64_t pad, mark; };   /* right before the block, 32 bytes */
#define HEAP_LIVE 0x6c6976652d626c6bu
#define HEAP_DEAD 0x646561642d626c6bu
#define HEAP_TAIL 16
/* Freed blocks wait here for a while before they are really given back, so that a late write is noticed. */
static struct { struct heap_block *block[256]; size_t at, bytes; } heap_dead; static int heap_lock;

static void heap_stop(const char *what, size_t size) { char s[200]; int n = snprintf(s, sizeof s, what, size); if (write(2, s, n) < 0) {} abort(); }
static void heap_enter(void) { while (__atomic_exchange_n(&heap_lock, 1, __ATOMIC_ACQUIRE)) usleep(0); }
static void heap_leave(void) { __atomic_store_n(&heap_lock, 0, __ATOMIC_RELEASE); }
static size_t heap_differs(const void *p, int byte, size_t n) { const unsigned char *c = (const unsigned char *)p; size_t i = 0; while (i < n && c[i] == byte) i++; return n - i; }
static void heap_look(struct heap_block *b) { if (heap_differs(b + 1, 0xDD, b->size)) heap_stop("A block of %zu bytes was written to after it was freed.\n", b->size); }
/* Looks through what was freed lately. Call it at the end of a test about freeing. */
static void heap_check(void) { for (size_t i = 0; i < 256; i++) if (heap_dead.block[i]) heap_look(heap_dead.block[i]); }

static void *heap_take(size_t size, size_t align)
{
    heap_enter(); bool refused = heap.grants == 0; if (heap.grants > 0) heap.grants--; if (!refused) heap.taken++; heap_leave();
    if (refused || size > PTRDIFF_MAX - 2 * align - 4096) { errno = ENOMEM; return 0; }
    char *base = (char *)__libc_malloc(sizeof(struct heap_block) + align + size + HEAP_TAIL); if (!base) return 0;
    char *p = (char *)(((uintptr_t)base + sizeof(struct heap_block) + align - 1) / align * align); struct heap_block *b = (struct heap_block *)p - 1;
    b->base = base; b->size = size; b->pad = b->mark = HEAP_LIVE; memset(p, 0xA5, size); memset(p + size, 0xFD, HEAP_TAIL); heap_enter(); heap.held++; heap.bytes += (long)size; heap_leave(); return p;
}
static struct heap_block *heap_block_of(void *p, const char *freed)
{
    struct heap_block *b = (struct heap_block *)p - 1; if ((uintptr_t)p == 0xDDDDDDDDDDDDDDDDu) heap_stop("free or realloc was given an address that was read from freed memory.\n", 0);
    if ((uintptr_t)p == 0xA5A5A5A5A5A5A5A5u) heap_stop("free or realloc was given an address that was never set: new memory is not empty.\n", 0);
    if ((uintptr_t)p % 16) heap_stop("free or realloc was given an address inside a block, not its start.\n", 0);
    if (b->mark == HEAP_DEAD) heap_stop(freed, b->size);
    if (b->mark != HEAP_LIVE || b->pad != HEAP_LIVE) heap_stop("free or realloc was given an address that malloc did not return, or something was written right before the block.\n", 0);
    if (heap_differs((char *)p + b->size, 0xFD, HEAP_TAIL)) heap_stop("Something was written behind the end of a block of %zu bytes.\n", b->size);
    return b;
}
void *malloc(size_t size) { return heap_tell(0, heap_take(size, 16), size, 0, HEAP_CALLER); }
void *calloc(size_t n, size_t size) { size_t all; if (__builtin_mul_overflow(n, size, &all)) { errno = ENOMEM; return 0; } void *p = heap_take(all, 16); if (p) memset(p, 0, all); return heap_tell(0, p, all, all, HEAP_CALLER); }
void *aligned_alloc(size_t align, size_t size) { return heap_tell(0, heap_take(size, align < 16 ? 16 : align), size, 0, HEAP_CALLER); }
void *memalign(size_t align, size_t size) { return heap_tell(0, heap_take(size, align < 16 ? 16 : align), size, 0, HEAP_CALLER); }
int posix_memalign(void **to, size_t align, size_t size) { void *p = heap_take(size, align < 16 ? 16 : align); if (!p) return ENOMEM; *to = heap_tell(0, p, size, 0, HEAP_CALLER); return 0; }
static void heap_give(void *p)
{
    if (!p) return;
    int e = errno; struct heap_block *b = heap_block_of(p, "A block of %zu bytes was freed twice.\n"); b->mark = HEAP_DEAD; memset(p, 0xDD, b->size);
    heap_enter(); heap.held--; heap.bytes -= (long)b->size; struct heap_block *old = b; if (b->size < 1 << 16) { old = heap_dead.block[heap_dead.at]; heap_dead.block[heap_dead.at] = b; heap_dead.at = (heap_dead.at + 1) % 256; } heap_leave();
    if (old) { heap_look(old); __libc_free(old->base); } errno = e;
}
void free(void *p) { heap_give(p); heap_tell(p, 0, 0, 0, HEAP_CALLER); }
void *realloc(void *p, size_t size)
{
    if (!p) return heap_tell(0, heap_take(size, 16), size, 0, HEAP_CALLER);
    struct heap_block *b = heap_block_of(p, "A block of %zu bytes was given to realloc after it was freed.\n"); if (!size) { heap_give(p); return heap_tell(p, 0, 0, 0, HEAP_CALLER); }
    void *to = heap_take(size, 16); if (!to) return 0; size_t kept = size < b->size ? size : b->size; memcpy(to, p, kept); heap_give(p); return heap_tell(p, to, size, kept, HEAP_CALLER);
}
#ifdef __cplusplus
}
#endif

static void *at_the_edge(const void *bytes, size_t n)
{
    size_t page = 4096, room = (n + page - 1) / page * page; char *p = (char *)mmap(0, room + page, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0); if (p == MAP_FAILED) abort();
    mprotect(p + room, page, PROT_NONE); if (n) memcpy(p + room - n, bytes, n); return p + room - n;
}
#endif
