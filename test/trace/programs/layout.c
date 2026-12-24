// Every kind of number, and every way of putting things together.
#include <complex.h>
#include <float.h>
#include <limits.h>
#include <math.h>
#include <stdalign.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <uchar.h>
#include <wchar.h>

enum color { RED, GREEN = 5, BLUE };
enum flags { READ = 1, WRITE = 2, RUN = 4, ALL = 7 };
enum below { LOW = -3, HIGH = 3 };
enum wide { SMALL = 1, HUGE_ONE = 0x7fffffffffffffffL };
struct bits { unsigned a : 3; int b : 5; unsigned : 0; unsigned long c : 40; bool d : 1; enum color e : 4; signed char f : 2; };
struct __attribute__((packed)) tight { char a; int b; double c; short d; unsigned e : 12; unsigned f : 20; };
struct over { char a; alignas(32) int b; char c; };
struct flex { int n; struct { short k; char v; } items[]; };
union any { int i; float f; unsigned char bytes[8]; struct { short lo, hi; }; double d; };
struct deep { struct { int x, y; union { int z; char c[4]; }; }; struct { struct bits b[2]; } in; int (*call)(int); void *nothing; struct deep *self; };
typedef struct { float x, y, z; } vec3;
typedef int row[4];
typedef float four __attribute__((vector_size(16)));

static int twice(int x) { return 2 * x; }

static double numbers(void)
{
    char c = 'x';
    signed char sc = -7;
    unsigned char uc = 200;
    short s = SHRT_MIN;
    unsigned short us = USHRT_MAX;
    int i = INT_MIN;
    unsigned u = UINT_MAX;
    long l = LONG_MIN;
    unsigned long ul = ULONG_MAX;
    long long ll = 9007199254740993;
    __int128 big = ((__int128)1 << 100) + 7;
    unsigned __int128 ubig = ~(unsigned __int128)0;
    __int128 below = -5;
    _BitInt(7) tiny = -60;
    unsigned _BitInt(12) twelve = 4000;
    _BitInt(200) huge = 1;
    huge <<= 150;
    bool yes = true, no = false;
    _Atomic int at = 3;
    atomic_fetch_add(&at, 4);
    wchar_t w = L'é';
    char16_t c16 = u'ß';
    char32_t c32 = U'𝄞';
    float f = 0.1f, inf = INFINITY, nothing = NAN, small = FLT_MIN / 8;
    double d = 0.1, least = DBL_TRUE_MIN, most = -DBL_MAX, minus = -0.0;
    long double ld = 1.0L / 3, lbig = LDBL_MAX, lsmall = LDBL_TRUE_MIN, lone = 1, lten = 1e21L, linf = -INFINITY;
    _Float16 half = 1.5f;
    _Float128 quad = 1.0F128 / 3;
    __float128 quad2 = -2.5;
    __bf16 brain = 3.0f;
    _Decimal32 d32 = 1.25DF;
    _Decimal64 d64 = -0.001DD;
    _Decimal128 d128 = 12345678901234567890.5DL;
    float complex fc = 1.5f - 2.0f * I;
    double complex dc = 3.0 + 4.0 * I;
    long double complex lc = 0.5L - 0.25L * I;
    int complex ic = 3 + 4i;
    four v = {1, 2, 3, 4};
    v = v * v;
    f = f + (float)c + sc + uc + s + us + i + u + l + ul + ll + yes + no + at + w + c16 + c32;
    return f + inf + nothing + small + d + least + most + minus + ld + lbig + lsmall + lone + lten + linf + half + quad + quad2 + brain + (double)d32 + (double)d64 + (double)d128 + crealf(fc) + creal(dc) + creall(lc) + __real__ ic + v[0] + big + ubig + below + tiny + twelve + (double)(huge >> 140);
}

static int parts(void)
{
    struct bits b = {.a = 5, .b = -9, .c = 0x9876543210, .d = 1, .e = BLUE, .f = -1};
    b.a++;
    struct tight t = {'q', -2, 0.25, 3, 4095, 0xFFFFF};
    struct over o = {.b = 6, .a = 'o'};
    struct flex *x = malloc(sizeof *x + 3 * sizeof x->items[0]);
    x->n = 3;
    for (int k = 0; k < x->n; k++) {
        x->items[k].k = k * 100;
        x->items[k].v = 'a' + k;
    }
    union any n = {.f = 1.0f};
    n.bytes[5] = 9;
    n.lo = 4;
    struct deep in = {.x = 1, .z = 0x41424344, .in = {.b = {[1] = {.b = 3}}}, .call = twice};
    in.self = &in;
    vec3 points[3] = {[2] = {1, 2, 3}, [0].y = 5};
    row table[2] = {[1] = {[3] = 8}};
    int *ends[3] = {&table[1][3], &table[0][0], NULL};
    int (*whole)[4] = &table[1];
    int (*call)(int) = in.call;
    enum color c = GREEN;
    enum flags how = READ | RUN, all = ALL, none = 0;
    enum below under = LOW;
    enum wide wide = HUGE_ONE;
    c = 9;
    char text[8] = "hey", full[3] = {'a', 'b', 'c'}, *two[2] = {"x", text};
    const char *late;
    int unset[3];
    unset[1] = 1;
    late = two[0];
    size_t away = offsetof(struct over, c);
    vec3 one = points[2], other;
    other = one;
    other.x = -1;
    int r = b.a + t.b + o.b + x->items[2].k + n.i + in.y + (int)points[2].z + (*whole)[3] + *ends[0] + call(4) + c + how + all + none + under + (int)wide + full[1] + late[0] + unset[1] + (int)away + (int)other.y;
    free(x);
    return r;
}

int main(void)
{
    double a = numbers();
    int b = parts();
    return a == b;
}
