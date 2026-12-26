/* check.h: tests for C, and for C++ from 20 on, small enough to read.

       #include "check.h"

       TEST(push_puts_the_new_node_first)
       {
           struct node *list = NULL;
           push(&list, 1); push(&list, 2);
           CHECK_EQ(list->value, 2);
           CHECK(list->next != NULL);
           CHECK_STR(name_of(list), "two");
       }

   There is no main to write. Every test runs in a process of its own: one that crashes, hangs or corrupts memory fails alone.
   What a test prints is shown only when it fails. With CHECK_OUT set to a file, results are written there as JSON lines instead.
   With CHECK_ONLY set to the name of a test, that one runs right here, so that a debugger or a recorder can follow it. */
#ifndef CHECK_H
#define CHECK_H
#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include <errno.h>
#include <fcntl.h>
#include <math.h>
#include <signal.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/prctl.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

struct check_test { const char *name; void (*run)(void); int line; double limit; };
static struct check_test check_all[512]; static int check_count; static FILE *check_to;
static void check_add(const char *name, void (*run)(void), int line, double limit) { if (check_count < 512) check_all[check_count++] = (struct check_test){ name, run, line, limit }; }

#define TEST(name) TEST_WITHIN(name, 5)
/* A test that may take longer (or must be faster), in seconds. */
#define TEST_WITHIN(name, seconds) static void check_run_##name(void); __attribute__((constructor)) static void check_add_##name(void) { check_add(#name, check_run_##name, __LINE__, seconds); } static void check_run_##name(void)

static void check_text(FILE *f, const char *s) { fputc('"', f); for (; s && *s; s++) if (*s == '"' || *s == '\\') fprintf(f, "\\%c", *s); else if (*s == '\n') fputs("\\n", f); else if (*s == '\t') fputs("\\t", f); else if ((unsigned char)*s < 32) fprintf(f, "\\u%04x", *s); else fputc(*s, f); fputc('"', f); }
__attribute__((noreturn)) static void check_fail(int line, const char *what, const char *op, const char *got, const char *want)
{
    fprintf(check_to, "{\"line\":%d,\"asserted\":", line); check_text(check_to, what); if (op) { fputs(",\"op\":", check_to); check_text(check_to, op); fputs(",\"got\":", check_to); check_text(check_to, got); fputs(",\"want\":", check_to); check_text(check_to, want); } fputs("}\n", check_to); fflush(check_to); fflush(0); _exit(77);
}
static void check_true(bool ok, const char *what, int line) { if (!ok) check_fail(line, what, 0, 0, 0); }
static void check_ints(long long a, long long b, const char *w, int l) { char x[32], y[32]; if (a == b) return; snprintf(x, sizeof x, "%lld", a); snprintf(y, sizeof y, "%lld", b); check_fail(l, w, "==", x, y); }
static void check_uints(unsigned long long a, unsigned long long b, const char *w, int l) { char x[32], y[32]; if (a == b) return; snprintf(x, sizeof x, "%llu", a); snprintf(y, sizeof y, "%llu", b); check_fail(l, w, "==", x, y); }
static void check_reals(double a, double b, const char *w, int l) { char x[40], y[40]; if (a == b || fabs(a - b) <= 1e-9 * fmax(fabs(a), fabs(b))) return; snprintf(x, sizeof x, "%.12g", a); snprintf(y, sizeof y, "%.12g", b); check_fail(l, w, "is close to", x, y); }
/* An address says nothing by itself: the one that is expected is shown as the test writes it, &row[2]. That text stands behind the zero of w. */
static void check_places(const void *a, const void *b, const char *w, int l) { char x[32], y[160]; if (a == b) return; snprintf(x, sizeof x, a ? "%p" : "NULL", a); snprintf(y, sizeof y, !b ? "NULL" : a ? "%s (%p)" : "%s", w + strlen(w) + 1, b); check_fail(l, w, "==", x, y); }
static void check_strings(const char *a, const char *b, const char *w, int l) { if (a == b || (a && b && !strcmp(a, b))) return; check_fail(l, w, "is", a ? a : "NULL", b ? b : "NULL"); }
static void check_bytes(const void *a, const void *b, size_t n, const char *w, int l) { char x[200] = "", y[200] = ""; if (!memcmp(a, b, n)) return; size_t i = 0; while (((const unsigned char *)a)[i] == ((const unsigned char *)b)[i]) i++; size_t from = i > 4 ? i - 4 : 0; for (size_t k = from; k < n && k < from + 16; k++) { sprintf(x + strlen(x), "%02x ", ((const unsigned char *)a)[k]); sprintf(y + strlen(y), "%02x ", ((const unsigned char *)b)[k]); } char op[64]; snprintf(op, sizeof op, "bytes %zu to %zu are", from, from + 15 < n ? from + 15 : n - 1); check_fail(l, w, op, x, y); }

#ifdef __cplusplus
#include <ranges>
#include <sstream>
#include <string>
/* Anything that can be written to a stream, and rows of such things: [a] [] [b]. */
template <class T> std::string check_shown(const T &x)
{
    std::ostringstream o; if constexpr (requires { o << x; }) o << std::boolalpha << x; else if constexpr (std::ranges::range<const T>) for (const auto &y : x) o << (o.tellp() ? " [" : "[") << check_shown(y) << "]"; else o << "a value that is different"; return o.str();
}
template <class A, class B> void check_same(const A &a, const B &b, const char *w, int l) { if (!(a == b)) check_fail(l, w, "==", check_shown(a).c_str(), check_shown(b).c_str()); }
#endif

#define CHECK(condition) check_true(!!(condition), #condition, __LINE__)
#ifdef __cplusplus
#define CHECK_EQ(got, want) check_same((got), (want), #got, __LINE__)
#else
/* Whole numbers of any type, characters, real numbers and pointers. */
#define CHECK_EQ(got, want) _Generic((got), float: check_reals, double: check_reals, unsigned char: check_uints, unsigned short: check_uints, unsigned: check_uints, unsigned long: check_uints, unsigned long long: check_uints, bool: check_ints, char: check_ints, signed char: check_ints, short: check_ints, int: check_ints, long: check_ints, long long: check_ints, default: check_places)((got), (want), #got "\0" #want, __LINE__)
#endif
#define CHECK_STR(got, want) check_strings((got), (want), #got, __LINE__)
#define CHECK_MEM(got, want, size) check_bytes((got), (want), (size), #got, __LINE__)
#define CHECK_NEAR(got, want, within) do { double check_g = (got), check_w = (want); if (!(fabs(check_g - check_w) <= (within))) { char x[40], y[40]; snprintf(x, sizeof x, "%.12g", check_g); snprintf(y, sizeof y, "%.12g", check_w); check_fail(__LINE__, #got, "is close to", x, y); } } while (0)

/* The program itself: the reader's main, in a process of its own, with these bytes to read. What it printed has a zero after it. */
#ifndef __cplusplus
struct check_ran { char *out; size_t size; int code; };
extern void your_main(void) __attribute__((weak));
static struct check_ran check_program(const void *in, size_t size)
{
    if (!your_main) check_fail(__LINE__, "your file has a main function", 0, 0, 0);
    int from = memfd_create("in", 0), to = memfd_create("out", 0), st = 0; for (size_t i = 0; i < size;) { ssize_t n = write(from, (const char *)in + i, size - i); if (n <= 0) abort(); i += n; } lseek(from, 0, SEEK_SET); fflush(0); pid_t p = fork();
    if (!p) { prctl(PR_SET_PDEATHSIG, SIGKILL); char name[] = "program", *args[] = { name, 0 }; dup2(from, 0); dup2(to, 1); setvbuf(stdout, 0, _IOFBF, BUFSIZ); int (*run)(int, char **); *(void **)&run = (void *)your_main; exit(run(1, args)); }
    waitpid(p, &st, 0); if (WIFSIGNALED(st)) { signal(WTERMSIG(st), SIG_DFL); raise(WTERMSIG(st)); }
    struct check_ran r = { 0, (size_t)lseek(to, 0, SEEK_END), WEXITSTATUS(st) }; r.out = (char *)calloc(r.size + 1, 1); for (size_t i = 0; i < r.size;) { ssize_t n = pread(to, r.out + i, r.size - i, i); if (n <= 0) abort(); i += n; } close(from); close(to); return r;
}
#endif

/* How long a process has stood in line for a processor. On a busy machine that is no fault of its own. */
static double check_queued(pid_t p) { char name[48]; unsigned long long ran, stood = 0; snprintf(name, sizeof name, "/proc/%d/schedstat", (int)p); FILE *f = fopen(name, "re"); if (f) { if (fscanf(f, "%llu %llu", &ran, &stood) != 2) stood = 0; fclose(f); } return stood / 1e6; }
static double check_clock(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1e3 + t.tv_nsec / 1e6; }
int main(void)
{
    const char *to = getenv("CHECK_OUT"); int failed = 0; FILE *all = to ? fopen(to, "we") : 0; signal(SIGPIPE, SIG_IGN); setvbuf(stdout, 0, _IONBF, 0);
    const char *only = getenv("CHECK_ONLY"); if (only) { check_to = fopen("/dev/null", "w"); for (int i = 0; i < check_count; i++) if (!strcmp(check_all[i].name, only)) check_all[i].run(); return 0; }
    if (all) { fprintf(all, "{\"count\":%d}\n", check_count); fflush(all); } double patience = 5; /* after one test that hangs, the others get a second each: it is often the same mistake */
    for (int i = 0; i < check_count; i++) {
        struct check_test *t = &check_all[i]; int said[2], told[2]; if (pipe(said) || pipe(told)) return 2; fflush(0); double began = check_clock(); pid_t p = fork();
        if (!p) { setpgid(0, 0); prctl(PR_SET_PDEATHSIG, SIGKILL); prctl(PR_SET_DUMPABLE, 0); /* a crash leaves no report behind, and takes no second to write one */ close(said[0]); close(told[0]); dup2(said[1], 1); dup2(said[1], 2); if (said[1] > 2) close(said[1]); fcntl(told[1], F_SETFD, FD_CLOEXEC); check_to = fdopen(told[1], "w"); t->run(); fflush(0); _exit(0); }
        setpgid(p, p); close(said[1]); close(told[1]); fcntl(said[0], F_SETFL, O_NONBLOCK); static char text[65536]; size_t n = 0; int st = 0, late = 0; ssize_t r;
        while (waitpid(p, &st, WNOHANG) == 0) { char waste[4096]; r = n < sizeof text - 1 ? read(said[0], text + n, sizeof text - 1 - n) : read(said[0], waste, sizeof waste); if (r > 0 && n < sizeof text - 1) n += r; double spent = check_clock() - began, most = (t->limit == 5 ? patience : t->limit) * 1000; if (spent > most && spent - check_queued(p) > most) { late = 1; patience = 1; kill(-p, SIGKILL); waitpid(p, &st, 0); break; } if (r <= 0) usleep(check_clock() - began < 20 ? 100 : 1000); }
        kill(-p, SIGKILL); while (n < sizeof text - 1 && (r = read(said[0], text + n, sizeof text - 1 - n)) > 0) n += r; text[n] = 0; char why[8192]; ssize_t w = read(told[0], why, sizeof why - 1); why[w > 0 ? w : 0] = 0; close(said[0]); close(told[0]);
        int ok = !late && WIFEXITED(st) && WEXITSTATUS(st) == 0; failed += !ok; double ms = check_clock() - began;
        if (all) { fprintf(all, "{\"test\":\"%s\",\"ok\":%s,\"ms\":%.2f,\"late\":%s,\"signal\":%d,\"exit\":%d,\"line\":%d,\"why\":%s,\"out\":", t->name, ok ? "true" : "false", ms, late ? "true" : "false", WIFSIGNALED(st) ? WTERMSIG(st) : 0, WIFEXITED(st) ? WEXITSTATUS(st) : -1, t->line, w > 0 ? strtok(why, "\n") : "null"); check_text(all, text); fputs("}\n", all); fflush(all); }
        else { printf("%s %s", ok ? "\033[32mok\033[0m  " : "\033[31mfail\033[0m", t->name); if (!ok) printf("\n     %s%s\n%s", late ? "did not come to an end" : WIFSIGNALED(st) ? strsignal(WTERMSIG(st)) : w > 0 ? why : "ended early", "", text); putchar('\n'); }
    }
    if (all) fclose(all); else printf("%d of %d passed\n", check_count - failed, check_count); return failed ? 1 : 0;
}
#endif
