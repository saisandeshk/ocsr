// Calls of every kind: structs passed and returned in each way, any number of arguments, calls out of a library, signals,
// jumps out of a function, other threads.
#include <complex.h>
#include <math.h>
#include <pthread.h>
#include <setjmp.h>
#include <signal.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

struct two { int a, b; };
struct mixed { double d; long n; };
struct swapped { long n; float f; };
struct floats { float x, y, z; };
struct large { long part[6]; };
struct one { char c; };
struct tree { int depth; struct large l; };
typedef struct { double x, y; } point;

static struct two make_two(int a) { struct two t = {a, a + 1}; return t; }
static struct mixed make_mixed(double d) { return (struct mixed){d, 7}; }
static struct swapped make_swapped(long n) { return (struct swapped){n, 0.5f}; }
static struct floats make_floats(float x) { return (struct floats){x, x + 1, x + 2}; }
static struct large make_large(long n) { struct large l; for (int i = 0; i < 6; i++) l.part[i] = n * i; return l; }
static struct one make_one(char c) { return (struct one){c}; }
static point make_point(double x) { return (point){x, -x}; }
static float make_float(void) { return 2.5f; }
static long double make_long(void) { return 1.25L; }
static double complex make_complex(void) { return 1.0 + 2.0 * I; }
static _Bool make_bool(int n) { return n > 2; }
static signed char make_char(void) { return -3; }
static __int128 make_wide(void) { return (__int128)3 << 70; }
static const char *make_text(void) { return "text"; }
static void make_nothing(int *p) { *p += 1; }

static struct tree recurse(struct tree t, int left)
{
    struct tree next = t;
    next.depth++;
    next.l.part[next.depth] = left;
    if (!left)
        return next;
    struct tree got = recurse(next, left - 1);
    got.l.part[0] += t.depth;
    return got;
}

static int sum(int n, ...)
{
    va_list ap;
    va_start(ap, n);
    int total = 0;
    for (int i = 0; i < n; i++) {
        int one = va_arg(ap, int);
        total += one;
    }
    double last = va_arg(ap, double);
    va_end(ap);
    return total + (int)last;
}

static int less(const void *a, const void *b)
{
    int x = *(const int *)a;
    int y = *(const int *)b;
    return (x > y) - (x < y);
}
static int sorted(void)
{
    int a[6] = {5, 1, 4, 1, 5, 9};
    int key = 4;
    qsort(a, 6, sizeof a[0], less);
    int *hit = bsearch(&key, a, 6, sizeof a[0], less);
    return (int)(hit - a);
}

static jmp_buf back;
static void deeper(int n) { char pad[64]; memset(pad, n, sizeof pad); if (!n) longjmp(back, 42); deeper(n - 1); }
static int jumps(void)
{
    volatile int before = 1;
    int r = setjmp(back);
    if (!r) {
        before = 2;
        deeper(3);
    }
    return before + r;
}

static volatile sig_atomic_t rang;
static void ring(int sig) { int here = sig + 1; rang += here; }
static int signals(void)
{
    struct sigaction a = {.sa_handler = ring};
    sigaction(SIGUSR1, &a, NULL);
    int before = 5;
    raise(SIGUSR1);
    before++;
    kill(getpid(), SIGUSR1);
    return before + rang;
}

static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static int shared;
static void *work(void *p)
{
    int *mine = p;
    for (int i = 0; i < 50; i++) {
        pthread_mutex_lock(&lock);
        shared++;
        pthread_mutex_unlock(&lock);
        *mine += i;
    }
    return mine;
}
static int threads(void)
{
    pthread_t t[3];
    int own[3] = {1, 2, 3};
    void *got;
    for (int i = 0; i < 3; i++)
        pthread_create(&t[i], NULL, work, &own[i]);
    for (int i = 0; i < 3; i++)
        pthread_join(t[i], &got);
    return shared + own[2] + *(int *)got;
}

static int children(void)
{
    int status, ends[2];
    char word[8];
    if (pipe(ends))
        return 0;
    pid_t p = fork();
    if (!p) {
        if (write(ends[1], "hi", 3) < 0)
            _exit(1);
        _exit(0);
    }
    waitpid(p, &status, 0);
    ssize_t n = read(ends[0], word, sizeof word);
    return (int)n + WEXITSTATUS(status);
}

static int library(void)
{
    char a[16], b[16], c[32], *end, *part, *rest;
    int x, y, got;
    double d, whole;
    strcpy(a, "one,two");
    strcat(a, "!");
    stpcpy(b, a);
    snprintf(c, sizeof c, "%s-%d", b, 0);
    got = sscanf("0 0 1.5 word", "%d %d %lf %15s", &x, &y, &d, a);
    long n = strtol("12ab", &end, 10);
    double f = modf(3.0, &whole);
    int e;
    double m = frexp(8.0, &e);
    char list[] = "p,q";
    part = strtok_r(list, ",", &rest);
    struct tm when;
    time_t zero = 0;
    gmtime_r(&zero, &when);
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    div_t q = div(7, 7);
    int copy[4];
    memcpy(copy, (int[4]){0, 0, 0, 1}, sizeof copy);
    return x + y + got + (int)(d + f + m + whole) + (int)n + *end + part[0] + *rest + when.tm_year + q.rem + e + copy[3] + (now.tv_sec > 0) + c[0];
}

int main(void)
{
    struct two t = make_two(3);
    struct mixed m = make_mixed(2.5);
    struct swapped s = make_swapped(9);
    struct floats f = make_floats(1);
    struct large l = make_large(4);
    struct one o = make_one('z');
    point p = make_point(0.5);
    float g = make_float();
    long double h = make_long();
    double complex z = make_complex();
    _Bool yes = make_bool(3);
    signed char c = make_char();
    __int128 w = make_wide();
    const char *text = make_text();
    make_nothing(&t.a);
    struct tree start = {0};
    struct tree end = recurse(start, 4);
    int all = sum(3, 10, 20, 30, 2.0) + sorted() + jumps() + signals() + threads() + children() + library();
    printf("%d %f %f %f %ld %c %f %f %Lf %f %d %d %d %s %d %d\n", t.a, m.d, s.f, f.z, l.part[5], o.c, p.y, g, h, creal(z), yes, c, (int)(w >> 70), text, end.depth, all > 0);
    return 0;
}
