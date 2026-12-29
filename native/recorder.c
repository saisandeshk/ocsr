// Runs a program and writes down everything it does, one line at a time.
//
//   recorder PLAN SHIM program name args…      stdin: the program's   stdout: the recording   fd 3: "m" records more
//
// The plan (made by shared/trace/dwarf.ts from the debug information) lists the addresses where lines begin, the
// functions they belong to and where the globals are. Every such address gets a breakpoint. At each one the program
// is stopped, its stack, globals and heap are compared with the copy from the stop before, and the differences are
// written out. shared/trace/timeline.ts reads them, and its comments describe the format.
//
// Three more kinds of breakpoint make the answer to "which line wrote this?" exact:
//   after calls    the store in `x = f()` belongs to this line, not to the last line of f
//   at stores      a value written over an equal one changes nothing, but it was written
//   at returns     to know what a function gave back, and that it is over
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/fs.h>
#include <signal.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/personality.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <sys/time.h>
#include <sys/uio.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include "log.h"
#if defined(__x86_64__)
#include "x86_64.h"
#else
#error "The recorder knows x86-64 only. Write a sibling of x86_64.h for this processor."
#endif

enum { PAGE = 4096, RED_ZONE = 128, WHOLE = 128 << 10, OUTPUT_LIMIT = 4 << 20, BYTES_LIMIT = 48 << 20, SECONDS_LIMIT = 8 };
enum { T_BEGIN = 1, T_POINT, T_OUTPUT, T_HEAP, T_WROTE, T_RESULT, T_SIGNAL, T_NOTE, T_PAUSE, T_LAST, T_END, T_OTHERS, T_HELD, T_MADE };
enum { NOTE_THREAD = 1, NOTE_FORK, NOTE_EXEC, NOTE_OUTPUT_CUT };
#define MAX(a, b) ((a) > (b) ? (a) : (b))
#define MIN(a, b) ((a) < (b) ? (a) : (b))
#define PUSH(list, count, item) do { if (((count) & ((count) - 1)) == 0) (list) = grow((list), ((count) ? (count) * 2 : 1) * sizeof *(list)); (list)[(count)++] = (item); } while (0)

static _Noreturn void die(const char *f, ...) { va_list a; va_start(a, f); vfprintf(stderr, f, a); va_end(a); fputc('\n', stderr); exit(1); }
static void *grow(void *p, size_t n) { p = realloc(p, n); if (!p) die("The recorder ran out of memory."); return p; }
static void *reserve(size_t n) { void *p = mmap(NULL, n, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0); if (p == MAP_FAILED) die("The recorder ran out of memory."); return p; }

/* ── What is written ─────────────────────────────────────────────────────── */

typedef struct { uint8_t *data; size_t n, room; } buffer_t;
static buffer_t out; static uint64_t sent;
static void room(buffer_t *b, size_t n) { if (b->n + n > b->room) b->data = grow(b->data, b->room = (b->n + n) * 2); }
static void byte(buffer_t *b, uint8_t v) { room(b, 1); b->data[b->n++] = v; }
static void bytes(buffer_t *b, const void *p, size_t n) { room(b, n); memcpy(b->data + b->n, p, n); b->n += n; }
static void number(buffer_t *b, uint64_t v) { room(b, 10); do { b->data[b->n++] = (v & 127) | (v > 127 ? 128 : 0); v >>= 7; } while (v); }
static void signed_number(buffer_t *b, int64_t v) { number(b, (uint64_t)v << 1 ^ (uint64_t)(v >> 63)); }
static void write_all(const void *p, size_t n) { for (size_t i = 0; i < n; ) { const ssize_t k = write(1, (const uint8_t *)p + i, n - i); if (k < 0 && errno == EINTR) continue; if (k <= 0) _exit(0); i += k; } }
// Records travel in packets, a length and that many bytes, so a reader never sees half of one.
static void flush(void) { if (!out.n) return; const uint32_t n = out.n; write_all(&n, 4); write_all(out.data, n); sent += n; out.n = 0; }

/* ── The program ─────────────────────────────────────────────────────────── */

typedef struct { uint64_t lo, hi; int64_t from_fp, from_sp, round, round_from; uint64_t frame, asked, makes; int result, busy; bool library, calls, fills, muted, unsure; } function_t;   // `calls`: tests, which hand the reader's functions their own variables; `round`: see Opening in dwarf.ts; `frame`: how far its frame reaches down; `busy`: how often it was stopped in for little since step `asked`; `fills`: it is a memcpy or memset of the program's own; `unsure`: some of its code was not understood
typedef struct { uint64_t at; int64_t off, round; int reg; } point_t;
typedef struct { uint64_t at; int64_t off; int reg; } row_t;                             // from this address on, the frame's top is this register and that much
typedef struct { int64_t at; uint32_t size; bool fixed; } store_t;                       // relative to the frame, or a fixed address
typedef struct { uint64_t at; insn_t insn; uint8_t code[16]; row_t rule; int point, after, function; bool store, result, copied; uint32_t stores, stores_end; } stop_t;
typedef struct { uint64_t lo, hi, known; uint8_t *copy; uint64_t copy_lo, copy_hi; bool heap, present, shared, opened; uint8_t *seen; uint64_t unseen; } range_t;   // [lo, known) has been compared before; `present`: every page of it exists; `shared`: others may change it; `opened`: it was reserved before; `seen`: of a mapped file, which pages the program has come to, and how many it has not

static int go = PTRACE_CONT;   // or PTRACE_SYSCALL for a program without libraries: nothing else tells what memory it asks the system for
static pid_t pid; static int memory, pagemap = -1, clear_refs = -1, output[2]; static uint64_t output_seen; static bool output_grew;
static uint64_t bias, text_lo, text_hi, own_lo, own_hi, file_lo, file_hi, slots; static int32_t *stop_at;   // `own`: without the library functions that were compiled into it
static point_t *points; static int point_count, after_count; static row_t *rows; static int row_count; static function_t *functions; static int function_count;
static stop_t *stops; static int stop_count; static store_t *stores; static int store_count;
static range_t *ranges; static int range_count; static range_t stack; static uint64_t stack_seen; static log_t *shared; static bool by_page;
static struct { uint64_t at, size, when; } *wrote; static int wrote_count;   // `when`: how far the log had come
static struct { uint64_t lo, hi; } *constants; static int constant_count;
static char own_file[4096]; static uint64_t args_at, args_count, names_count, tls_size, tls_align, limit = 50000, steps, resumed_at, resumed_bytes, compared, register_mask, register_copy[REGS]; static uint8_t *fresh; static size_t fresh_room;
static int last_point = -1, last_function = -1, thread_count, muted_count; static uint64_t last_cfa; static bool begun, finished; static int crashed;   // `crashed`: the signal that ended it
static struct { int function; uint64_t cfa, sp; } *frames; static int frame_count, frame_room;                // the main thread's active calls

static bool forked;   // the kernel copies the pages a child shares before it lets process_vm_readv read them. Through the file it does not.
static bool peek(uint64_t at, void *to, size_t n) { const struct iovec l = {to, n}, r = {(void *)at, n}; return (forked ? pread(memory, to, n, at) : process_vm_readv(pid, &l, 1, &r, 1, 0)) == (ssize_t)n; }
static void poke(int file, uint64_t at, const void *from, size_t n) { if (pwrite(file, from, n, at) != (ssize_t)n) die("The program's memory could not be changed: %s.", strerror(errno)); }

/* ── Memory that is followed ─────────────────────────────────────────────── */

static void renew(uint64_t lo, uint64_t hi);
static range_t *add_range(uint64_t lo, uint64_t hi, uint64_t most, bool heap) {
    renew(lo, lo + most);
    const range_t r = {.lo = lo, .hi = hi, .known = lo, .copy = reserve(most), .copy_lo = lo, .copy_hi = lo + most, .heap = heap}; PUSH(ranges, range_count, r); return &ranges[range_count - 1];
}
static bool mapping(uint64_t at, const char *named, uint64_t *lo, uint64_t *hi, bool *is_heap) {
    char path[64], line[512]; snprintf(path, sizeof path, "/proc/%d/maps", pid); FILE *f = fopen(path, "r"); bool found = false;
    while (f && !found && fgets(line, sizeof line, f)) if (sscanf(line, "%lx-%lx", lo, hi) == 2) { found = named ? strstr(line, named) != NULL : at >= *lo && at < *hi; if (is_heap) *is_heap = strstr(line, "[heap]"); }
    if (f) fclose(f);
    return found;
}
// The memory of the libraries is not followed. Where it is has to be known, or a pointer into it would seem to lead nowhere.
static void tell_others(void) {
    char path[64], line[8192]; snprintf(path, sizeof path, "/proc/%d/maps", pid); FILE *f = fopen(path, "r"); if (!f) return;
    static struct { uint64_t lo, hi; } found[4096]; int n = 0; uint64_t lo, hi; char may;
    while (n < 4096 && fgets(line, sizeof line, f)) {
        line[strcspn(line, "\n")] = 0; const char *name = strpbrk(line, "/["); if (sscanf(line, "%lx-%lx %c", &lo, &hi, &may) != 3 || may != 'r' || (name && (!strcmp(name, own_file) || !strcmp(name, "[stack]") || !strcmp(name, "[heap]")))) continue;
        if (n && found[n - 1].hi == lo) found[n - 1].hi = hi; else found[n].lo = lo, found[n++].hi = hi;
    }
    fclose(f); byte(&out, T_OTHERS); number(&out, n); for (int i = 0; i < n; i++) { number(&out, found[i].lo); number(&out, found[i].hi - found[i].lo); }
}
static void follow_block(uint64_t at, uint64_t size) {
    for (int i = 0; i < range_count; i++) { range_t *r = &ranges[i]; if (r->heap && at >= r->copy_lo && at + size <= r->copy_hi) { r->hi = MAX(r->hi, at + size); return; } }
    uint64_t lo, hi; bool brk = false; if (!mapping(at, NULL, &lo, &hi, &brk)) return;
    if (brk) add_range(lo, at + size, 4UL << 30, true);                                                   // the main heap grows upwards from here
    else if (size >= 64 << 10) add_range(at, at + size, size, false);                                      // malloc gives a large block its own mapping
    else { const uint64_t arena = at & ~((64UL << 20) - 1); add_range(MAX(arena, lo), at + size, 64UL << 20, true); }   // a thread's own heap
}

// Compares fresh bytes with the copy, writes the differences as runs, and brings the copy up to date. What lies in
// [strange_lo, strange_hi) was not stored by the program: it had been left there when the program got the memory.
typedef struct { buffer_t b; uint64_t end; int count; } runs_t; static runs_t changes, leftovers; static uint64_t strange_lo, strange_hi;
static void run(runs_t *to, uint64_t at, const uint8_t *now, size_t n) { signed_number(&to->b, (int64_t)(at - to->end)); number(&to->b, n); bytes(&to->b, now, n); to->end = at + n; to->count++; }
static void compare(uint64_t at, const uint8_t *now, uint8_t *old, size_t n) {
    typedef uint64_t wide __attribute__((vector_size(32), aligned(1), may_alias)); size_t i = 0;
    while (i < n) {
        while (i + 32 <= n) { const wide d = *(const wide *)(now + i) ^ *(const wide *)(old + i); if (d[0] | d[1] | d[2] | d[3]) break; i += 32; }
        while (i < n && now[i] == old[i]) i++;
        if (i >= n) return;
        size_t e = i + 1; while (e < n && now[e] != old[e] && at + e != strange_hi) e++;
        run(at + i >= strange_lo && at + i < strange_hi ? &leftovers : &changes, at + i, now + i, e - i); memcpy(old + i, now + i, e - i); i = e;
    }
}
// Memory that went back to the system. When it comes again it is zero, and whoever reads the recording still has the old bytes.
static range_t *ghosts; static int ghost_count;
static void from_file(range_t *r) { r->unseen = (r->hi - r->lo + PAGE - 1) / PAGE; r->seen = reserve(r->unseen); }
static range_t copy_of(const range_t *r, uint64_t lo, uint64_t hi) {
    range_t c = {.lo = lo, .hi = hi, .known = MIN(r->known, hi), .copy = reserve(hi - lo), .copy_lo = lo, .copy_hi = hi, .shared = r->shared, .opened = r->opened}; memcpy(c.copy, r->copy + (lo - r->copy_lo), MIN(hi, r->hi) - lo);
    if (r->seen) { from_file(&c); for (uint64_t at = lo; at < hi; at += PAGE) if (r->seen[(at - r->copy_lo) / PAGE]) c.seen[(at - lo) / PAGE] = 1, c.unseen--; }
    return c;
}
static void unfollow(uint64_t lo, uint64_t hi) {
    for (int i = range_count - 1; i >= 0; i--) {
        range_t *r = &ranges[i]; const uint64_t a = MAX(r->lo, lo), b = MIN(r->hi, hi); if (r->heap || a >= b) continue;
        const range_t gone = copy_of(r, a, b), rest = b < r->hi && a > r->lo ? copy_of(r, b, r->hi) : (range_t){0}; PUSH(ghosts, ghost_count, gone); r->present = false;
        if (a > r->lo) r->hi = a, r->known = MIN(r->known, a);
        else if (b < r->hi) r->lo = b, r->known = MAX(r->known, b);
        else { munmap(r->copy, r->copy_hi - r->copy_lo); *r = ranges[--range_count]; }
        if (rest.copy) PUSH(ranges, range_count, rest);
    }
}
static void unfollow_block(uint64_t at) { for (int i = 0; i < range_count; i++) if (!ranges[i].heap && ranges[i].lo == at) { unfollow(at, ranges[i].hi); return; } }
static void emptied(uint64_t lo, uint64_t hi, uint8_t *copy) {
    static const uint8_t zero[PAGE]; strange_lo = lo; strange_hi = hi; for (uint64_t at = lo; at < hi; at += PAGE) compare(at, zero, copy + (at - lo), MIN(PAGE, hi - at));
    strange_hi = 0;
}
static void renew(uint64_t lo, uint64_t hi) {
    for (int i = ghost_count - 1; i >= 0; i--) {
        range_t *g = &ghosts[i]; const uint64_t a = MAX(g->lo, lo), b = MIN(g->hi, hi); if (a >= b) continue;
        emptied(a, b, g->copy + (a - g->lo)); if (a == g->lo && b == g->hi) { munmap(g->copy, g->hi - g->lo); *g = ghosts[--ghost_count]; }
    }
}
// The program has thrown these pages away but keeps their place. They will be empty when it comes back to them, or as the file has them.
static void drop(uint64_t lo, uint64_t hi, bool heap_only) {
    lo = (lo + PAGE - 1) & -PAGE; hi &= -PAGE;
    for (int i = 0; i < range_count; i++) {
        range_t *r = &ranges[i]; const uint64_t a = MAX(r->lo, lo), b = MIN(r->hi, hi); if (a >= b || r->shared || (heap_only && !r->heap)) continue;
        r->present = false; if (!r->seen) emptied(a, b, r->copy + (a - r->copy_lo)); else for (uint64_t at = a; at < b; at += PAGE) { uint8_t *seen = &r->seen[(at - r->copy_lo) / PAGE]; r->unseen += *seen; *seen = 0; }
    }
}
static struct iovec *wanted; static uint8_t **wanted_copy; static int wanted_count, wanted_copy_count; static size_t wanted_bytes;
static void want(uint64_t lo, uint64_t hi, uint8_t *copy) {
    if (hi <= lo) return;
    if (wanted_count && (uint64_t)wanted[wanted_count - 1].iov_base + wanted[wanted_count - 1].iov_len == lo && wanted_copy[wanted_count - 1] + wanted[wanted_count - 1].iov_len == copy) wanted[wanted_count - 1].iov_len += hi - lo;
    else { const struct iovec v = {(void *)lo, hi - lo}; PUSH(wanted, wanted_count, v); PUSH(wanted_copy, wanted_copy_count, copy); }
    wanted_bytes += hi - lo;
}
// Some kernels are built without marks on the pages that are written. A page that was just written shows whether this one is.
static bool marks_pages(void) {
    uint8_t *page = reserve(PAGE); page[0] = 1; uint64_t bits = 0; const int f = open("/proc/self/pagemap", O_RDONLY | O_CLOEXEC);
    const bool yes = !getenv("OCSR_TRACE_UNMARKED") && f >= 0 && pread(f, &bits, 8, (uint64_t)page / PAGE * 8) == 8 && bits >> 55 & 1;
    if (f >= 0) close(f);
    munmap(page, PAGE); return yes;
}
// Asks the kernel which pages were written since the last stop, or, with `all`, which exist. A page the program never
// touched is not read: that would touch it, and a program can tell.
static void want_pages(uint64_t lo, uint64_t hi, uint8_t *copy, bool all) {
    if (hi <= lo) return;
#ifdef PAGEMAP_SCAN
    static struct page_region found[512]; static bool old_kernel;
    for (uint64_t at = lo & -PAGE, end = (hi + PAGE - 1) & -PAGE; !old_kernel; ) {
        struct pm_scan_arg q = {.size = sizeof q, .start = at, .end = end, .vec = (uint64_t)found, .vec_len = 512, .category_mask = all ? 0 : PAGE_IS_SOFT_DIRTY, .category_anyof_mask = PAGE_IS_PRESENT | PAGE_IS_SWAPPED, .return_mask = PAGE_IS_PRESENT | PAGE_IS_SWAPPED};
        const int n = ioctl(pagemap, PAGEMAP_SCAN, &q); if (n < 0) { old_kernel = errno != EFAULT; break; }
        for (int i = 0; i < n; i++) { const uint64_t a = MAX(found[i].start, lo), b = MIN(found[i].end, hi); want(a, b, copy + (a - lo)); }
        if (q.walk_end >= end || q.walk_end <= at) return;
        at = q.walk_end;
    }
    if (!old_kernel) return;
#endif
    static uint64_t bits[4096];   // bit 63 present, 62 swapped, 55 written
    for (uint64_t at = lo & -PAGE; at < hi; at += sizeof bits / 8 * PAGE) {
        const uint64_t pages = MIN(sizeof bits / 8, (hi - at + PAGE - 1) / PAGE); if (pread(pagemap, bits, pages * 8, at / PAGE * 8) != (ssize_t)(pages * 8)) return;
        for (uint64_t i = 0; i < pages; i++) if (bits[i] >> 62 && (all || bits[i] >> 55 & 1)) { const uint64_t a = MAX(at + i * PAGE, lo), b = MIN(at + (i + 1) * PAGE, hi); want(a, b, copy + (a - lo)); }
    }
}
// Pages of a mapped file that the program has come to since. All that is in them is news, also where it is zero.
static void meet(range_t *r) {
    uint64_t bits[512]; uint8_t now[PAGE];
    for (uint64_t from = r->lo; r->unseen && from < r->hi && pread(pagemap, bits, sizeof bits, from / PAGE * 8) == sizeof bits; from += 512 * PAGE)
        for (uint64_t at = from, i = 0; i < 512 && at < r->hi; i++, at += PAGE) {
            uint8_t *seen = &r->seen[(at - r->copy_lo) / PAGE], *copy = r->copy + (at - r->copy_lo); const size_t n = MIN(PAGE, r->hi - at); if (*seen || !(bits[i] >> 62) || !peek(at, now, n)) continue;
            for (size_t k = 0; k < n; k++) copy[k] = ~now[k];
            *seen = 1; r->unseen--; want(at, at + n, copy);
        }
}
// `below`: how much of the stack under `sp` is about to be used. What lies there now was left by others.
static void differences(uint64_t sp, bool with_stack, uint64_t below) {
    uint64_t lo = 0;
    if (with_stack && sp - RED_ZONE - below >= stack.copy_lo && sp < stack.copy_hi) lo = sp - RED_ZONE - below;
    wanted_count = wanted_copy_count = 0; wanted_bytes = 0;
    if (lo) {   // below where the stack ended last time, nothing was compared then, so all of it is
        const uint64_t sure = by_page ? MIN(stack.hi, MAX(stack_seen, lo + 2 * PAGE)) : stack.hi; want(lo, sure, stack.copy + (lo - stack.copy_lo)); if (sure < stack.hi) want_pages(sure, stack.hi, stack.copy + (sure - stack.copy_lo), false); stack_seen = lo;
    }
    for (int i = 0; i < range_count; i++) {
        range_t *r = &ranges[i]; uint8_t *copy = r->copy + (r->lo - r->copy_lo); if (r->hi != r->known) r->present = false;
        if (r->seen) meet(r);
        if (r->shared && !r->seen) want(r->lo, r->hi, copy);   // the program has not come to a page that a child may have filled
        else if (r->shared) want_pages(r->lo, r->hi, copy, true);
        else if (by_page) { want_pages(r->lo, r->known, copy, false); want_pages(r->known, r->hi, copy + (r->known - r->lo), true); }
        else if (r->present) want(r->lo, r->hi, copy);
        else { const size_t before = wanted_bytes; want_pages(r->lo, r->hi, copy, true); r->present = wanted_bytes - before == r->hi - r->lo; }
        r->known = r->hi;
    }
    if (wanted_bytes > fresh_room) { if (fresh) munmap(fresh, fresh_room); fresh = reserve(fresh_room = wanted_bytes * 2); }
    uint8_t *to = fresh;
    for (int i = 0; i < wanted_count; ) {
        const int n = MIN(wanted_count - i, 1024); size_t want_n = 0; for (int k = 0; k < n; k++) want_n += wanted[i + k].iov_len;
        const struct iovec l = {to, want_n}; const bool whole = !forked && process_vm_readv(pid, &l, 1, wanted + i, n, 0) == (ssize_t)want_n;
        for (int k = 0; k < n; k++, i++) {
            const uint64_t at = (uint64_t)wanted[i].iov_base, size = wanted[i].iov_len; if (whole || peek(at, to, size)) compare(at, to, wanted_copy[i], size);
            else for (uint64_t a = 0, b; a < size; a = b) { b = MIN(size, ((at + a) & -PAGE) + PAGE - at); if (peek(at + a, to + a, b - a)) compare(at + a, to + a, wanted_copy[i] + a, b - a); }   // part of it is gone
            to += size;
        }
    }
    // Reading a lot at every stop is slow. From here on the kernel marks the pages that are written, if it can.
    if (wanted_bytes > WHOLE && pagemap >= 0 && clear_refs >= 0) by_page = true;
    if (by_page && pwrite(clear_refs, "4", 1, 0) != 1) by_page = false;
}

/* ── Which process it is ─────────────────────────────────────────────────── */

// A test may start the reader's program in a process of its own. Where a line of it will run first nobody knows, so until then all
// processes are kept, and the one that comes to such a line is the one that is recorded. The others go on alone.
static pid_t first_pid, kin[64]; static int kin_count; static bool output_apart;
static bool is_kin(int tid) { for (int i = 0; i < kin_count; i++) if (kin[i] == tid) return true; return false; }
static int open_of(pid_t p, const char *what, int flags) { char path[64]; snprintf(path, sizeof path, "/proc/%d/%s", p, what); return open(path, flags | O_CLOEXEC); }
static bool open_memory(void) {
    memory = open_of(pid, "mem", O_RDWR); pagemap = open_of(pid, "pagemap", O_RDONLY); clear_refs = marks_pages() ? open_of(pid, "clear_refs", O_WRONLY) : -1; return memory >= 0;
}
// Takes our marks out of a process that has its own copy of the code.
static void unmark(pid_t p) {
    const int f = open_of(p, "mem", O_RDWR); if (f < 0) return;
    for (int i = 0; i < stop_count; i++) if (pwrite(f, stops[i].code, TRAP_SIZE, stops[i].at) < 0) break;
    close(f);
}
static void follow(pid_t child) {
    for (int i = 0; i < kin_count; i++) if (kin[i] == child) kin[i] = pid;
    close(memory); if (pagemap >= 0) close(pagemap); if (clear_refs >= 0) close(clear_refs);
    pid = child; forked = true; if (!open_memory()) die("The program's memory could not be opened: %s.", strerror(errno));
    // What it prints may go into a file of its own, where the test looks for it.
    struct stat ours, its; const int to = open_of(pid, "fd/1", O_RDONLY | O_NONBLOCK);
    if (to >= 0 && !fstat(to, &its) && S_ISREG(its.st_mode) && !fstat(output[0], &ours) && (its.st_ino != ours.st_ino || its.st_dev != ours.st_dev)) output[0] = to, output_apart = true, output_seen = 0; else if (to >= 0) close(to);
}
// A new process or thread begins with a stop that the kernel makes for us, and nobody has sent it. It can be here before its parent has
// said that there is a child: then it waits. Handed on like any other signal, it would stop the child for good.
static pid_t early[1024]; static int early_count;
static bool newborn(int tid, int sig, int event) {
    siginfo_t i; if (sig != SIGSTOP || event || early_count == sizeof early / sizeof *early || ptrace(PTRACE_GETSIGINFO, tid, 0, &i) || i.si_code != SI_USER || i.si_pid) return false;
    early[early_count++] = tid; return true;
}
static void await_birth(pid_t child) {
    for (int i = 0; i < early_count; i++) if (early[i] == child) { early[i] = early[--early_count]; return; }
    int st; while (waitpid(child, &st, __WALL) < 0 && errno == EINTR) ;
}
// One of the others has stopped. It may have come to a mark of ours before that was taken out.
static void leave(int tid, int sig, int event) {
    for (int i = 0; i < kin_count; i++) if (kin[i] == tid) kin[i--] = kin[--kin_count];
    if (event == PTRACE_EVENT_FORK || event == PTRACE_EVENT_VFORK || event == PTRACE_EVENT_CLONE) { unsigned long child = 0; ptrace(PTRACE_GETEVENTMSG, tid, 0, &child); await_birth(child); ptrace(PTRACE_DETACH, child, 0, 0); }
    regs_t r;
    if (sig == SIGTRAP && !event && !ptrace(PTRACE_GETREGS, tid, 0, &r)) { const uint64_t at = PC(&r) - TRAP_SIZE; if (at >= text_lo && at < text_hi && stop_at[at - text_lo] >= 0) PC(&r) = at, ptrace(PTRACE_SETREGS, tid, 0, &r); }
    ptrace(PTRACE_DETACH, tid, 0, event || (sig & 0x7f) == SIGTRAP ? 0 : sig);
}
// The process that began it all has its own work to end: it looks at what the program did, and takes away what it has made for it.
static void wait_for_kin(void) {
    int st; for (int i = 0; pid != first_pid && i < 100; i++) { const int tid = waitpid(-1, &st, __WALL | WNOHANG); if (tid > 0 && WIFSTOPPED(st)) { if (!newborn(tid, WSTOPSIG(st), st >> 16)) leave(tid, WSTOPSIG(st), st >> 16); } else if (tid == first_pid) return; else if (tid <= 0) usleep(20000); }
}

/* ── What happened since the last stop ───────────────────────────────────── */

// Both streams go to the end of one file, so what they say is in the order it was said. Whoever wrote last stands at the end of the file.
static void said(int stream, uint64_t to) {
    if (to <= output_seen) return;
    const size_t n = to - output_seen; byte(&out, T_OUTPUT); byte(&out, stream + 1); number(&out, n); room(&out, n);
    if (pread(output[0], out.data + out.n, n, output_seen) != (ssize_t)n) die("The program's output could not be read.");
    out.n += n; output_seen = to;
}
static void drain_output(void) {
    struct stat s; if (fstat(output[0], &s) || (uint64_t)s.st_size == output_seen) return;
    const uint64_t size = s.st_size, first = lseek(output[0], 0, SEEK_CUR), second = lseek(output[1], 0, SEEK_CUR); output_grew = true;
    if (size < output_seen) output_seen = 0;   // it has emptied the file: /dev/stdout opened anew
    if (output_seen >= OUTPUT_LIMIT) { output_seen = size; return; }
    if (output_apart) said(0, MIN(size, OUTPUT_LIMIT)); else said(first > second, MIN(MIN(first, second), OUTPUT_LIMIT)), said(second > first, MIN(size, OUTPUT_LIMIT));
    if (size >= OUTPUT_LIMIT) byte(&out, T_NOTE), byte(&out, NOTE_OUTPUT_CUT), number(&out, 0);
}
// What it has printed and not sent yet waits in the buffer of its stdout, and is lost if it dies before the line ends.
static void held_output(void) {
    static uint64_t from, to; const bool grew = output_grew; output_grew = false;
    uint64_t file, f[15]; if (!shared || !shared->out || !peek(shared->out, &file, 8) || !file || !peek(file, f, sizeof f)) return;   // f[4], f[5]: from where to where; f[14]: the descriptor
    if (f[5] < f[4] || f[5] - f[4] > 64 << 10 || (int)f[14] != 1) f[4] = f[5] = 0;
    if (f[4] == from && f[5] == to && !grew) return;
    if (from == to && f[4] != f[5]) {   // its output may go elsewhere by now
        char path[64]; struct stat a, b; snprintf(path, sizeof path, "/proc/%d/fd/1", pid); if (stat(path, &a) || fstat(output[0], &b) || a.st_ino != b.st_ino || a.st_dev != b.st_dev) return;
    }
    const bool more = !grew && f[4] == from && f[5] > to && to > from; const uint64_t at = more ? to : f[4], n = f[5] - at;
    if (n || from != to) { byte(&out, T_HELD); byte(&out, more); number(&out, n); room(&out, n); if (peek(at, out.data + out.n, n)) out.n += n; else die("The program's memory could not be read."); }
    from = f[4]; to = f[5];
}
static void add_wrote(uint64_t at, uint64_t size, uint64_t when) { if (size) { const __typeof__(*wrote) w = {at, size, when}; PUSH(wrote, wrote_count, w); } }
// What a new block held is nothing the program has stored, and what was stored there before does not count any more.
static void found(const entry_t *e, uint64_t when) {
    const uint64_t lo = e->from, hi = lo + e->held; const size_t at = e->kept % KEPT_SIZE, first = MIN(e->held, KEPT_SIZE - at);
    for (int i = 0, n = wrote_count; i < n; i++) if (wrote[i].when <= when && wrote[i].at < hi && wrote[i].at + wrote[i].size > lo) {
        const uint64_t end = wrote[i].at + wrote[i].size; wrote[i].size = wrote[i].at < lo ? lo - wrote[i].at : 0; if (end > hi) add_wrote(hi, end - hi, wrote[i].when);
    }
    for (int i = 0; i < range_count; i++) if (ranges[i].heap && lo >= ranges[i].copy_lo && hi <= ranges[i].copy_hi) {
        uint8_t *copy = ranges[i].copy + (lo - ranges[i].copy_lo); strange_lo = lo; strange_hi = hi;
        compare(lo, shared->kept + at, copy, first); compare(lo + first, shared->kept, copy + first, e->held - first); strange_hi = 0; return;
    }
}
// Blocks a library made for itself are marked, so that forgetting to free them is not held against anyone, and those of
// a shared library once more: nobody sees what it stores in them.
static int asked_by(uint64_t caller) { return !(caller >= own_lo && caller < own_hi) << 4 | (caller < file_lo || caller >= file_hi) << 5; }
static uint64_t break_lo, break_hi;
// Memory the program got from the system. What follows directly on a piece that it got the same way makes that larger.
static void follow_map(const entry_t *e, bool opened) {
    uint64_t lo = e->at, hi = lo + e->size; bool grown = false; const bool file = !opened && e->from & MAP_IS_FILE;
    if (!opened && e->from & MAP_IS_BREAK) { if ((grown = lo == break_hi)) lo = break_lo; break_lo = lo; break_hi = hi; follow_block(lo, hi - lo); }
    else {
        range_t *before = NULL; for (int i = 0; i < range_count && opened; i++) if (ranges[i].opened && ranges[i].hi == lo) before = &ranges[i];
        if (!opened) unfollow(lo, hi);
        if (before) { grown = true; renew(lo, hi); const range_t all = copy_of(before, before->lo, hi); munmap(before->copy, before->copy_hi - before->copy_lo); *before = all; lo = all.lo; }
        else { range_t *r = add_range(lo, hi, hi - lo, false); r->opened = opened; r->shared = !opened && e->from & MAP_IS_SHARED && e->size <= 4 << 20; if (file) from_file(r); }
    }
    byte(&out, T_HEAP); byte(&out, LOG_MAP | asked_by(e->more) | file << 6 | grown << 7); number(&out, lo); number(&out, hi - lo);
}
static bool is_followed(uint64_t lo, uint64_t hi) {
    for (int i = 0; i < range_count; i++) if (ranges[i].lo < hi && ranges[i].hi > lo) return true;
    return (lo < stack.copy_hi && hi > stack.copy_hi - (126 << 20)) || (lo < file_hi && hi > file_lo);
}
static void drain_log(void) {
    if (!shared) return;
    const uint64_t end = __atomic_load_n(&shared->written, __ATOMIC_ACQUIRE); uint64_t i = shared->read;
    for (; i < end; i++) {
        entry_t *e = &shared->entry[i % LOG_SIZE]; const uint32_t op = __atomic_load_n(&e->op, __ATOMIC_ACQUIRE); if (!op) break;   // another thread is still writing it
        if (op == LOG_WROTE) add_wrote(e->at, e->size, i + 1);
        else if (op == LOG_DROP) drop(e->at, e->at + e->size, false);
        else if (op == LOG_OPEN && is_followed(e->at, e->at + e->size)) ;
        else if (op == LOG_MAP || op == LOG_OPEN) follow_map(e, op == LOG_OPEN);
        else {
            byte(&out, T_HEAP); byte(&out, op | (op == LOG_ALLOC ? asked_by(e->more) : 0)); number(&out, e->at); if (op != LOG_FREE) number(&out, e->size); if (op == LOG_MOVED) number(&out, e->more);
            if (op == LOG_ALLOC) { follow_block(e->at, e->size); if (e->held) found(e, i); }
            else if (op == LOG_UNMAP) { unfollow(e->at, e->at + e->size); drop(e->at, e->at + e->size, true); if (e->at < break_hi && e->at + e->size >= break_hi) break_hi = MAX(e->at, break_lo); }
            else unfollow_block(op == LOG_MOVED ? e->more : e->at);
        }
        if (e->held) __atomic_store_n(&shared->kept_read, e->kept + e->held, __ATOMIC_RELEASE);
        e->op = 0;
    }
    shared->full = 0; __atomic_store_n(&shared->read, i, __ATOMIC_RELEASE);
}

// The same from a program without libraries, which asks the system itself.
static struct { int op; uint64_t at, size; int flags; } *calls; static int call_count;
static void at_syscall(int tid) {
    regs_t r; uint64_t lost[2] = {0}, got[2] = {0}; int flags = 0; __typeof__(*calls) c;
    if (!finished && !ptrace(PTRACE_GETREGS, tid, 0, &r) && memory_call(&r, lost, got, &flags)) {
        if (lost[1]) { c = (__typeof__(c)){LOG_UNMAP, lost[0], lost[1], 0}; PUSH(calls, call_count, c); }
        if (got[1]) { c = (__typeof__(c)){LOG_MAP, got[0], got[1], flags}; PUSH(calls, call_count, c); }
    }
    ptrace(go, tid, 0, 0);
}
static void drain_calls(void) {
    for (int i = 0; i < call_count; i++) {
        const uint64_t lo = calls[i].at, hi = lo + ((calls[i].size + PAGE - 1) & -PAGE); const bool file = calls[i].op == LOG_MAP && !(calls[i].flags & MAP_ANONYMOUS); byte(&out, T_HEAP); byte(&out, calls[i].op | file << 6); number(&out, lo); number(&out, hi - lo);
        unfollow(lo, hi); if (calls[i].op == LOG_UNMAP) continue;
        range_t *r = add_range(lo, hi, hi - lo, false); r->shared = calls[i].flags & MAP_SHARED && hi - lo <= 4 << 20; if (file) from_file(r);
    }
    call_count = 0;
}

static uint64_t nanoseconds(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1000000000ULL + t.tv_nsec; }
static void step(const regs_t *r, int point, int function, uint64_t cfa, bool with_stack) {
    if (!begun) {
        begun = true; __atomic_store_n(&shared->owner, (uint32_t)pid, __ATOMIC_RELEASE); for (int i = 0; i < kin_count; i++) unmark(kin[i]);
        byte(&out, T_BEGIN); number(&out, bias); number(&out, tls_size ? THREAD_BASE(r) - ((tls_size + tls_align - 1) & -tls_align) : 0); number(&out, args_at); number(&out, args_count); number(&out, names_count); tell_others();
        for (int i = 0; i < stop_count; i++) if (stops[i].after >= 0) { byte(&out, T_POINT); number(&out, stops[i].after); number(&out, stops[i].at - bias); }
        for (int i = 0; i < constant_count; i++) { const size_t n = constants[i].hi - constants[i].lo; uint8_t *now = reserve(n), *zero = reserve(n); if (peek(constants[i].lo, now, n)) compare(constants[i].lo, now, zero, n); munmap(now, n); munmap(zero, n); }
        if (tls_size) { const uint64_t n = (tls_size + tls_align - 1) & -tls_align; add_range(THREAD_BASE(r) - n, THREAD_BASE(r), n, false); }
    }
    drain_output(); held_output(); drain_log(); drain_calls(); const uint64_t from = nanoseconds();
    const bool opens = point >= 0 && point < point_count && points[point].at == functions[function].lo; const uint64_t below = opens ? functions[function].frame : 0;
    while (frame_count && (frames[frame_count - 1].cfa < cfa || (frames[frame_count - 1].cfa == cfa && (opens || frames[frame_count - 1].function != function)))) frame_count--;
    if (!frame_count || frames[frame_count - 1].cfa != cfa) { if (frame_count == frame_room) frames = grow(frames, (frame_room = frame_room * 2 + 64) * sizeof *frames); frames[frame_count].function = function; frames[frame_count].sp = SP(r); frames[frame_count++].cfa = cfa; }
    if (opens && functions[function].makes) { byte(&out, T_MADE); number(&out, FIRST_ARGUMENT(r)); number(&out, functions[function].makes); }
    // Below where the stack ended when this frame was last seen lies what calls have left. What the program has stored there since is known from its code.
    if (with_stack && !functions[function].unsure) strange_lo = SP(r) - RED_ZONE - below, strange_hi = frames[frame_count - 1].sp;
    // Above the first frame are those of its callers, who need not be the reader's: a test. What they stored before is known the same way.
    if (!steps) stack.hi = args_at - 8, strange_lo = SP(r) - RED_ZONE - below, strange_hi = stack.hi;
    frames[frame_count - 1].sp = SP(r); differences(SP(r), with_stack, below); strange_hi = 0; compared += nanoseconds() - from;
    for (int i = 0; register_mask >> i; i++) if (register_mask >> i & 1 && i < REGS) { const uint64_t v = reg_value(r, i); compare(256 + 8 * i, (const uint8_t *)&v, (uint8_t *)&register_copy[i], 8); }
    if (register_mask >> REGS) {   // the ones for floating numbers, from 17 on
        static uint8_t copy[16 * 16]; uint8_t now[16 * 16]; if (vectors(pid, now)) for (int i = 0; i < 16; i++) if (register_mask >> (REGS + i) & 1) compare(512 + 16 * i, now + 16 * i, copy + 16 * i, 16);
    }
    for (int i = 0; i < wrote_count; i++) if (wrote[i].size) { byte(&out, T_WROTE); signed_number(&out, (int64_t)(wrote[i].at - cfa)); number(&out, wrote[i].size); }
    wrote_count = 0;
    byte(&out, 128 | (cfa != last_cfa) | (changes.count > 0) << 1 | (leftovers.count > 0) << 2); number(&out, point); if (cfa != last_cfa) signed_number(&out, (int64_t)(cfa - last_cfa));
    if (leftovers.count) { number(&out, leftovers.count); bytes(&out, leftovers.b.data, leftovers.b.n); }
    if (changes.count) { number(&out, changes.count); bytes(&out, changes.b.data, changes.b.n); }
    changes.b.n = leftovers.b.n = changes.count = leftovers.count = 0; changes.end = leftovers.end = cfa;   // the log may have to be read before the next step
    last_point = point; last_function = function; last_cfa = cfa; steps++;
}

/* ── Breakpoints ─────────────────────────────────────────────────────────── */

static stop_t *stop_for(uint64_t at) {
    int32_t *i = &stop_at[at - text_lo]; if (*i >= 0) return &stops[*i];
    *i = stop_count; const stop_t s = {.at = at, .point = -1, .after = -1, .function = -1}; PUSH(stops, stop_count, s); return &stops[stop_count - 1];
}
static row_t rule_at(const function_t *f, uint64_t at) {
    int lo = 0, hi = row_count; while (lo < hi) { const int m = (lo + hi) / 2; if (rows[m].at <= at) lo = m + 1; else hi = m; }
    return lo && rows[lo - 1].at >= f->lo ? rows[lo - 1] : (row_t){.reg = -1};
}
// Reads the code of a function from start to end, looking for calls, stores and returns. A store that always follows
// a stop is noted there; one that a jump may skip or lead to gets a stop of its own.
static void scan(const uint8_t *text, uint8_t *reached, int number_) {
    function_t *f = &functions[number_]; int now = -1; if (f->fills) { stop_t *s = stop_for(f->lo); s->store = true; s->function = number_; return; } f->frame = frame_size(text + (f->lo - text_lo), f->hi - f->lo);
    for (uint64_t at = f->lo; at < f->hi; ) {
        const insn_t i = decode(text + (at - text_lo)); if (!i.len) { f->unsure = true; at++; continue; }
        if (i.near_target && i.flow != CALL && at + i.target >= f->lo && at + i.target < f->hi) reached[at + i.target - text_lo] = 1;
        at += i.len;
    }
    for (uint64_t at = f->lo; at < f->hi; ) {
        if (stop_at[at - text_lo] >= 0 && stops[stop_at[at - text_lo]].point >= 0) { now = stop_at[at - text_lo]; stops[now].function = number_; stops[now].stores = stops[now].stores_end = store_count; }
        else if (reached[at - text_lo]) now = -1;
        const insn_t i = decode(text + (at - text_lo));
        if (!i.len) { now = -1; for (at++; at < f->hi && stop_at[at - text_lo] < 0; at++) ; continue; }   // not understood: go on at the next line
        if (i.store) {
            const row_t rule = rule_at(f, at); const int64_t base = i.base >= 0 && i.base == rule.reg ? rule.off : i.base == 6 && rule.reg < 0 ? f->from_fp : i.base == 7 ? f->from_sp : 0; const bool plain = i.index < 0 && !i.thread_local_ && !i.repeat;
            if (now >= 0 && plain && (i.pc_relative || base)) { const store_t s = {i.pc_relative ? (int64_t)(at + i.len + i.offset) : i.offset - base, i.store, i.pc_relative}; PUSH(stores, store_count, s); stops[now].stores_end = store_count; }
            else if (!f->library || f->calls || !plain || (i.base != 6 && i.base != 7)) { stop_t *s = stop_for(at); s->store = true; s->function = number_; }
        }
        if (i.flow == RETURN && !f->library) { stop_t *s = stop_for(at); s->result = true; s->function = number_; }
        at += i.len;
        if (i.flow == CALL && at < f->hi && !f->library) { stop_t *s = stop_for(at); s->function = number_; if (s->point < 0) { s->after = point_count + after_count++; now = s - stops; s->stores = s->stores_end = store_count; } }
        else if (i.flow != NEXT) now = -1;
    }
}
static void place_breakpoints(void) {
    const size_t n = text_hi - text_lo; uint8_t *text = malloc(n + 16), *patched = malloc(n), *copies; if (!text || !patched || pread(memory, text, n, text_lo) != (ssize_t)n) die("The program's code could not be read.");
    memset(text + n, 0, 16); stop_at = reserve(n * 4); memset(stop_at, -1, n * 4);
    for (int i = 0; i < point_count; i++) if (points[i].at >= text_lo && points[i].at < text_hi) stop_for(points[i].at)->point = i;
    uint8_t *reached = reserve(n); for (int i = 0; i < function_count; i++) scan(text, reached, i);
    munmap(reached, n);
    // A copy of every instruction we stop at, somewhere near, followed by a jump back.
    regs_t r; ptrace(PTRACE_GETREGS, pid, 0, &r); const size_t size = ((size_t)stop_count * SLOT + PAGE - 1) & -PAGE;
    for (int i = 1; i < 64 && !slots; i++) slots = remote_map(pid, ((text_lo & -PAGE) - size - (uint64_t)i * (16UL << 20)) & -PAGE, size);
    copies = calloc(1, size); memcpy(patched, text, n);
    for (int i = 0; i < stop_count; i++) {
        stop_t *s = &stops[i]; memcpy(s->code, text + (s->at - text_lo), 16); s->insn = decode(s->code); s->rule = rule_at(&functions[s->function], s->at);
        s->copied = slots && relocate(s->code, &s->insn, s->at, slots + (uint64_t)i * SLOT, copies + (size_t)i * SLOT); memcpy(patched + (s->at - text_lo), TRAP, TRAP_SIZE);
    }
    if (slots) poke(memory, slots, copies, size);
    poke(memory, text_lo, patched, n); free(text); free(patched); free(copies);
}
// Goes on from a breakpoint as if it were not there.
static void pass(int tid, const stop_t *s, regs_t *r) {
    if (s->copied) { PC(r) = slots + (uint64_t)(s - stops) * SLOT; ptrace(PTRACE_SETREGS, tid, 0, r); ptrace(go, tid, 0, 0); return; }
    PC(r) = s->at; ptrace(PTRACE_SETREGS, tid, 0, r); poke(memory, s->at, s->code, TRAP_SIZE); int st = 0; ptrace(PTRACE_SINGLESTEP, tid, 0, 0); while (waitpid(tid, &st, __WALL) < 0 && errno == EINTR) ;
    if (WIFSTOPPED(st)) { if (!functions[s->function].muted) poke(memory, s->at, TRAP, TRAP_SIZE); ptrace(go, tid, 0, WSTOPSIG(st) == SIGTRAP ? 0 : WSTOPSIG(st)); }
}
// Stopping other threads, which are not recorded, millions of times in a busy loop helps nobody, and neither does
// stopping at every store of a library's sort. A function stopped in too often loses its breakpoints until the main
// thread is at a line of the program again. What a library stores meanwhile is seen, except for a zero over a zero.
static void mute(int function, bool on) {
    functions[function].muted = on; muted_count += on ? 1 : -1;
    for (int i = 0; i < stop_count; i++) if (stops[i].function == function) poke(memory, stops[i].at, on ? stops[i].code : TRAP, TRAP_SIZE);
}
static void busy(int function) {
    function_t *f = &functions[function]; if (f->asked != steps) f->asked = steps, f->busy = 0;
    if (f->muted || ++f->busy < 2000) return;
    for (int i = 0; i < frame_count; i++) if (frames[i].function == function) return;
    mute(function, true);
}
static uint64_t frame_of(const stop_t *s, const regs_t *r) {
    if (s->point >= 0) return (reg_value(r, points[s->point].reg) + points[s->point].off) & points[s->point].round;
    const function_t *f = &functions[s->function]; return f->round != -1 ? (reg_value(r, 6) + f->round_from) & f->round : reg_value(r, s->rule.reg) + s->rule.off;
}
static void at_breakpoint(int tid, const stop_t *s, regs_t *r) {
    if (!begun && tid != pid && s->point >= 0 && !functions[s->function].library && is_kin(tid)) follow(tid);
    PC(r) = s->at; if (tid != pid || functions[s->function].library) busy(s->function); else for (int i = 0; muted_count && i < function_count; i++) if (functions[i].muted) mute(i, false);
    if (tid == pid && !finished) {
        const uint64_t cfa = s->point >= 0 || s->after >= 0 ? frame_of(s, r) : 0;
        // After a call, stop only if the call led through lines of the program's own.
        if (s->point >= 0 || (s->after >= 0 && (cfa != last_cfa || s->function != last_function))) step(r, s->point >= 0 ? s->point : s->after, s->function, cfa, true);
        for (uint32_t i = s->stores; i < s->stores_end; i++) add_wrote(stores[i].fixed ? (uint64_t)stores[i].at : cfa + stores[i].at, stores[i].size, shared->written);
        if (s->store && functions[s->function].fills) add_wrote(reg_value(r, 5), reg_value(r, 1), shared->written);   // its first argument and its third
        else if (s->store) add_wrote(store_address(&s->insn, r, s->at), store_size(&s->insn, r), shared->written);
        if (s->result) { uint8_t v[80]; const int mask = functions[s->function].result, n = mask ? results(tid, r, mask, v) : 0; byte(&out, T_RESULT); byte(&out, n); bytes(&out, v, n); }
        if (steps - resumed_at >= limit || sent + out.n - resumed_bytes > BYTES_LIMIT || compared > SECONDS_LIMIT * 1000000000ULL) {   // a lot of steps, a lot to send, or a lot of memory to look at
            byte(&out, T_PAUSE); flush(); char c = 0; while (read(3, &c, 1) < 0 && errno == EINTR) ;
            if (c != 'm') { kill(pid, SIGKILL); wait_for_kin(); exit(0); }
            resumed_at = steps; resumed_bytes = sent; compared = 0;
        }
    }
    pass(tid, s, r);
}

/* ── Signals, threads, children ──────────────────────────────────────────── */

static bool fatal(int sig) {
    if (sig == SIGCHLD || sig == SIGURG || sig == SIGWINCH || sig == SIGCONT || sig == SIGSTOP || sig == SIGTSTP || sig == SIGTTIN || sig == SIGTTOU) return false;
    char path[64], line[256]; snprintf(path, sizeof path, "/proc/%d/status", pid); FILE *f = fopen(path, "r"); uint64_t handled = 0, m;
    while (f && fgets(line, sizeof line, f)) if (sscanf(line, "SigIgn: %lx", &m) == 1 || sscanf(line, "SigCgt: %lx", &m) == 1) handled |= m;
    if (f) fclose(f);
    return !(handled >> (sig - 1) & 1);
}
// The line an address belongs to: the last point at or before it in its function.
static const stop_t *line_of(uint64_t pc) {
    if (slots && pc >= slots && pc < slots + (uint64_t)stop_count * SLOT) pc = stops[(pc - slots) / SLOT].at;
    for (int i = 0; i < function_count; i++) if (pc >= functions[i].lo && pc < functions[i].hi) for (uint64_t at = pc; at >= functions[i].lo; at--) { const int32_t s = stop_at[at - text_lo]; if (s >= 0 && (stops[s].point >= 0 || stops[s].after >= 0)) return &stops[s]; }
    return NULL;
}
static void at_signal(int tid, int sig) {
    if (sig == SIGTRAP && shared && shared->full) { drain_log(); ptrace(go, tid, 0, 0); return; }
    if (begun && !finished && !crashed && sig != SIGCHLD) {
        const bool end = fatal(sig); siginfo_t info = {0}; ptrace(PTRACE_GETSIGINFO, tid, 0, &info); const bool fault = sig == SIGSEGV || sig == SIGBUS;
        byte(&out, T_SIGNAL); byte(&out, sig); byte(&out, end | (tid != pid) << 1 | (fault && info.si_code > 0 && info.si_code != SI_KERNEL) << 2); number(&out, fault ? (uint64_t)info.si_addr : 0);
        if (end) {
            crashed = sig; regs_t r; ptrace(PTRACE_GETREGS, tid, 0, &r); const stop_t *s = tid == pid ? line_of(PC(&r)) : NULL;
            // In the program's own code the registers say where it is; inside a library, the last line that ran does.
            const bool here = s && (s->function == last_function); byte(&out, T_LAST); step(&r, here ? MAX(s->point, s->after) : last_point, last_function, last_cfa, tid == pid); flush();
            kill(pid, SIGKILL); sig = 0;   // everything is known now, and handing a core dump to the system can take seconds
        }
    }
    ptrace(go, tid, 0, sig);
}
static void at_event(int tid, int event) {
    unsigned long child = 0; ptrace(PTRACE_GETEVENTMSG, tid, 0, &child);
    if (event == PTRACE_EVENT_CLONE || event == PTRACE_EVENT_FORK || event == PTRACE_EVENT_VFORK) {
        await_birth(child);
        const bool thread = event == PTRACE_EVENT_CLONE;
        if (!finished && begun) { byte(&out, T_NOTE); byte(&out, thread ? NOTE_THREAD : NOTE_FORK); number(&out, thread ? (unsigned long)++thread_count : child); if (thread) tell_others(); }
        if (event == PTRACE_EVENT_FORK && !begun && kin_count < (int)(sizeof kin / sizeof *kin)) { kin[kin_count++] = child; ptrace(go, child, 0, 0); }
        else if (event == PTRACE_EVENT_FORK) forked = true, unmark(child), ptrace(PTRACE_DETACH, child, 0, 0);
        else ptrace(go, child, 0, 0);
    } else if (event == PTRACE_EVENT_EXEC) {
        if (tid == pid && begun && !finished) { byte(&out, T_NOTE); byte(&out, NOTE_EXEC); number(&out, 0); finished = true; flush(); }
        ptrace(PTRACE_DETACH, tid, 0, 0); return;
    } else if (event == PTRACE_EVENT_EXIT && tid == pid && begun && !finished) {
        // One more look, so that the effect of the last line, and what was never freed, can be seen.
        if (!crashed) { regs_t r; ptrace(PTRACE_GETREGS, tid, 0, &r); byte(&out, T_LAST); step(&r, last_point, last_function, last_cfa, false); }
        finished = true; flush();
    }
    ptrace(go, tid, 0, 0);
}

/* ── Start ───────────────────────────────────────────────────────────────── */

static uint64_t first_segment; static struct { uint64_t lo, hi; } *data; static int data_count;
static void read_plan(const char *path) {
    FILE *f = fopen(path, "r"); char line[256]; if (!f) die("The plan could not be read."); uint64_t a, b, i; long c, d, g, h; int e;
    while (fgets(line, sizeof line, f)) {
        if (sscanf(line, "at %lx %d %ld %ld", &a, &e, &c, &g) == 4) { const point_t p = {a, c, g, e}; PUSH(points, point_count, p); }
        else if (sscanf(line, "fn %lx %lx %ld %ld %d %ld %ld %lu", &a, &b, &c, &d, &e, &g, &h, &i) == 8) { const function_t p = {.lo = a, .hi = b, .from_fp = c, .from_sp = d, .result = e, .round = g, .round_from = h, .makes = i}; PUSH(functions, function_count, p); }
        else if (sscanf(line, "row %lx %d %ld", &a, &e, &c) == 3) { const row_t p = {a, c, e}; PUSH(rows, row_count, p); }
        else if (sscanf(line, "library %lx %lx %d", &a, &b, &e) == 3) { const function_t p = {.lo = a, .hi = b, .round = -1, .library = true, .calls = e}; PUSH(functions, function_count, p); }
        else if (sscanf(line, "fills %lx %lx", &a, &b) == 2) { const function_t p = {.lo = a, .hi = b, .round = -1, .library = true, .fills = true}; PUSH(functions, function_count, p); }
        else if (sscanf(line, "data %lx %lx", &a, &b) == 2) { const __typeof__(*data) p = {a, b}; PUSH(data, data_count, p); }
        else if (sscanf(line, "const %lx %lx", &a, &b) == 2) { const __typeof__(*constants) p = {a, b}; PUSH(constants, constant_count, p); }
        else if (sscanf(line, "tls %lu %lu", &a, &b) == 2) tls_size = a, tls_align = b ? b : 1;
        else if (sscanf(line, "base %lx", &a) == 1) first_segment = a;
        else if (sscanf(line, "limit %lu", &a) == 1) limit = a;
        else if (!strcmp(line, "alone\n")) go = PTRACE_SYSCALL;
        else if (sscanf(line, "registers %lx", &a) == 1) register_mask = a;
    }
    fclose(f);
}
static void start(const char *shim, char **argv) {
    const int log = memfd_create("log", 0), high = 900; if (ftruncate(log, sizeof(log_t))) die("No room for the log."); shared = mmap(NULL, sizeof(log_t), PROT_READ | PROT_WRITE, MAP_SHARED, log, 0); if (shared == MAP_FAILED) die("No room for the log.");
    char same[64]; snprintf(same, sizeof same, "/proc/self/fd/%d", memfd_create("output", MFD_CLOEXEC));
    for (int i = 0; i < 2; i++) if ((output[i] = fcntl(open(same, O_RDWR | O_APPEND | O_CLOEXEC), F_DUPFD_CLOEXEC, 100)) < 0) die("No room for the program's output.");
    pid = fork(); if (pid < 0) die("The program could not be started: %s.", strerror(errno));
    if (!pid) {
        const struct rlimit none = {0, 0}; setrlimit(RLIMIT_CORE, &none); dup2(output[0], 1); dup2(output[1], 2); setpgid(0, 0);   // what it sends to its group is not for us
        const char *before = getenv("LD_PRELOAD"); char number_[16], preload[4096]; snprintf(number_, sizeof number_, "%d", dup2(log, high)); snprintf(preload, sizeof preload, "%s%s%s", shim, before ? ":" : "", before ? before : "");
        close(3); if (log != high) close(log); setenv("OCSR_TRACE_LOG", number_, 1); setenv("OCSR_TRACE_PRELOAD", before ? before : "", 1); setenv("LD_PRELOAD", preload, 1);
        personality(personality(0xffffffff) | ADDR_NO_RANDOMIZE); ptrace(PTRACE_TRACEME, 0, 0, 0); raise(SIGSTOP); execv(argv[0], argv + 1); _exit(127);
    }
    close(log); int st; waitpid(pid, &st, 0); if (!WIFSTOPPED(st)) die("The program could not be started.");
    if (ptrace(PTRACE_SETOPTIONS, pid, 0, PTRACE_O_EXITKILL | PTRACE_O_TRACESYSGOOD | PTRACE_O_TRACEEXEC | PTRACE_O_TRACECLONE | PTRACE_O_TRACEFORK | PTRACE_O_TRACEVFORK | PTRACE_O_TRACEEXIT)) die("This machine does not let one program follow another (ptrace: %s).", strerror(errno));
    ptrace(PTRACE_CONT, pid, 0, 0); waitpid(pid, &st, 0); if (st >> 8 != (SIGTRAP | PTRACE_EVENT_EXEC << 8)) die("The program could not be started.");
    first_pid = pid; if (!open_memory()) die("The program's memory could not be opened: %s.", strerror(errno));
    char path[64];
    char *exe = own_file; uint64_t lo, hi; const ssize_t n = readlink((snprintf(path, sizeof path, "/proc/%d/exe", pid), path), exe, sizeof own_file - 1); if (n <= 0) die("The program's file is not where it was."); exe[n] = 0; if (!mapping(0, exe, &lo, &hi, NULL)) die("The program is not in memory.");
    file_lo = lo; bias = lo - (first_segment & -PAGE); regs_t r; ptrace(PTRACE_GETREGS, pid, 0, &r); if (!mapping(SP(&r), NULL, &lo, &hi, NULL)) die("The program has no stack.");
    // The arguments and the environment lie above main's frame. A program may write into them: strtok does.
    args_at = SP(&r) + 8; if (!peek(SP(&r), &args_count, 8) || args_count > 1 << 16) args_count = 0;
    add_range(args_at, hi, hi - args_at, false); for (uint64_t x; peek(args_at + 8 * (args_count + 1 + names_count), &x, 8) && x; names_count++) ;
    stack = (range_t){.copy_lo = hi - (1UL << 30), .copy_hi = hi, .copy = reserve(1UL << 30)}; stack_seen = hi;
    for (int i = 0; i < point_count; i++) points[i].at += bias;
    for (int i = 0; i < row_count; i++) rows[i].at += bias;
    text_lo = own_lo = UINT64_MAX;
    for (int i = 0; i < function_count; i++) {
        function_t *f = &functions[i]; f->lo += bias; f->hi += bias; text_lo = MIN(text_lo, f->lo); text_hi = MAX(text_hi, f->hi); if (!f->library) own_lo = MIN(own_lo, f->lo), own_hi = MAX(own_hi, f->hi);
    }
    if (!own_hi) die("Nothing to record.");
    file_hi = text_hi; for (int i = 0; i < data_count; i++) file_hi = MAX(file_hi, data[i].hi + bias);
    for (int i = 0; i < constant_count; i++) { constants[i].lo += bias; constants[i].hi += bias; }
    for (int i = 0; i < data_count; i++) add_range(data[i].lo + bias, data[i].hi + bias, data[i].hi - data[i].lo, false);
    place_breakpoints();
}
static void on_alarm(int sig) { (void)sig; }

int main(int argc, char **argv) {
    if (argc < 5) die("recorder PLAN SHIM PROGRAM NAME ARGS…");
    prctl(PR_SET_PDEATHSIG, SIGKILL); read_plan(argv[1]); start(argv[2], argv + 3);
    // While the program is busy or waiting, what has been recorded must not wait with it.
    const struct sigaction a = {.sa_handler = on_alarm}; sigaction(SIGALRM, &a, NULL); const struct itimerval t = {{0, 20000}, {0, 20000}}; setitimer(ITIMER_REAL, &t, NULL);
    ptrace(go, pid, 0, 0); int st = 0;
    for (;;) {
        const int tid = waitpid(-1, &st, __WALL);
        if (tid < 0) { if (errno == EINTR) { if (begun) drain_output(); flush(); continue; } break; }
        if (!WIFSTOPPED(st)) { if (tid == pid) break; continue; }
        const int sig = WSTOPSIG(st), event = st >> 16;
        if (newborn(tid, sig, event)) continue;
        if (begun && is_kin(tid)) leave(tid, sig, event);
        else if (sig == (SIGTRAP | 0x80)) at_syscall(tid);
        else if (event == PTRACE_EVENT_STOP) ptrace(go, tid, 0, 0);
        else if (event) at_event(tid, event);
        else {
            regs_t r; const stop_t *s = NULL;
            if (sig == SIGTRAP && !ptrace(PTRACE_GETREGS, tid, 0, &r)) { const uint64_t at = PC(&r) - TRAP_SIZE; if (at >= text_lo && at < text_hi && stop_at[at - text_lo] >= 0) s = &stops[stop_at[at - text_lo]]; }
            if (s) at_breakpoint(tid, s, &r); else at_signal(tid, sig);
        }
        if (out.n > 64 << 10) flush();
    }
    drain_output(); byte(&out, T_END); byte(&out, crashed || WIFSIGNALED(st)); number(&out, crashed ? crashed : WIFSIGNALED(st) ? WTERMSIG(st) : WEXITSTATUS(st)); flush(); wait_for_kin(); return 0;
}
