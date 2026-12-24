// Every kind of value C has. SEE(x) prints "@x=value"; the recording must show the same x at that moment.
#include <complex.h>
#include <float.h>
#include <limits.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <threads.h>
#define SEE(format, x) printf("@" #x "=" format "\n", x)

typedef unsigned char byte;
typedef struct point { short x; double y; } point;
typedef point pair[2];
typedef int (*operation)(int, int);
enum color { RED = -1, GREEN, BLUE = 7 };
enum flags { READ = 1, WRITE = 2, RUN = 4 };
struct bits { unsigned low : 3; signed middle : 5; unsigned : 2; unsigned high : 22; bool on : 1; long long wide : 40; };
union number { int whole; float real; byte raw[4]; };
struct deep {
    char name[8]; struct { uint8_t r, g; } color;
    union { int number; float fraction; }; struct { struct { long down; } inner; } outer;
    point corners[2]; const char *label; struct deep *self; operation apply;
};
struct tail { int count; double items[]; };
struct pixel { uint8_t r, g, b; };

int global = 41; static double hidden = 2.5; int table[2][3] = {{1, 2, 3}, {4, 5, 6}}; const int constant = 99; thread_local int own = 5; static struct pixel white = {255, 254, 253};
static int add(int a, int b) { return a + b; }
static int twice_static(void) { static int calls = 10; calls += 5; SEE("%d", calls); return calls; }

static void integers(void) {
    signed char sc = -100; unsigned char uc = 200; short s = -30000; unsigned short us = 60000; int i = INT_MIN; unsigned u = 4000000000u; long l = -5000000000L; unsigned long ul = ULONG_MAX; long long ll = LLONG_MIN; int8_t i8 = -8; uint64_t u64 = 1ull << 63; size_t size = 12; bool yes = true, no = false; const volatile int cv = 77; _Atomic int atom = 6; register int fast = 123;
    __int128 huge = (__int128)1 << 100; char letter = 'q', newline = '\n';
    SEE("%d", sc); SEE("%d", uc); SEE("%d", s); SEE("%d", us); SEE("%d", i); SEE("%u", u); SEE("%ld", l); SEE("%lu", ul); SEE("%lld", ll); SEE("%d", i8); SEE("%lu", u64); SEE("%zu", size); SEE("%d", yes); SEE("%d", no); SEE("%d", cv); SEE("%d", atom); SEE("%d", fast); SEE("%d", letter); SEE("%d", newline);
    fast *= 2; s = 7; huge >>= 90; int small = (int)huge; SEE("%d", fast); SEE("%d", s); SEE("%d", small);
    printf("@huge=%d\n", (int)huge);
}
static void reals(void) {
    float f = 0.1f, big = FLT_MAX, tiny = 1e-45f; double d = 0.1, third = 1.0 / 3, max = DBL_MAX, minus = -0.0; long double ld = 0.1L, large = 1e4000L, exact = 3.25L, less = -1234567.875L; double complex z = 3 - 4 * I;
    SEE("%.9g", f); SEE("%.9g", big); SEE("%.9g", tiny); SEE("%.17g", d); SEE("%.17g", third); SEE("%.17g", max); SEE("%.17g", minus); SEE("%.18Lg", ld); SEE("%.18Lg", large); SEE("%.18Lg", exact); SEE("%.18Lg", less);
    printf("@z=%g - %gi\n", creal(z), -cimag(z)); f /= 3; d *= 1e10; ld = ld * ld; SEE("%.9g", f); SEE("%.17g", d); SEE("%.18Lg", ld);
}
static void shapes(int n) {
    struct bits b = {5, -7, 1234567, true, -123456789012LL}; union number either = {.real = 1.5f}; struct deep deep = {"pixel", {200, 17}, {.fraction = 0.25f}, {{-9}}, {{1, 1.5}, {-2, -2.5}}, "a label", NULL, add}; pair two = {{3, 3.5}, {4, 4.5}}; enum color c = BLUE, r = RED; enum flags mode = READ | RUN;
    int grid[2][3][2] = {{{1, 2}, {3, 4}, {5, 6}}, {{7, 8}, {9, 10}, {11, 12}}}, any[n], rows[n][2]; for (int k = 0; k < n; k++) { any[k] = k * k; rows[k][0] = k; rows[k][1] = -k; }
    struct tail *tail = malloc(sizeof *tail + 3 * sizeof(double)); tail->count = 3; for (int k = 0; k < 3; k++) tail->items[k] = k / 2.0; deep.self = &deep; int *heap = calloc(4, sizeof *heap); heap[2] = 22; int **indirect = &heap; char text[] = "hey \"you\""; const char *words[] = {"one", "two", NULL};
    SEE("%d", b.low); SEE("%d", b.middle); SEE("%d", b.high); SEE("%d", b.on); SEE("%lld", (long long)b.wide); b.middle = 9; b.low = 7; SEE("%d", b.middle); SEE("%d", b.low); SEE("%d", b.high);
    SEE("%d", either.whole); SEE("%g", either.real); SEE("%d", either.raw[3]); printf("@deep.name=\"%s\"\n", deep.name); SEE("%d", deep.color.r); SEE("%d", deep.color.g); SEE("%g", deep.fraction); SEE("%ld", deep.outer.inner.down); SEE("%d", deep.corners[1].x); SEE("%g", deep.corners[1].y); printf("@deep.label=\"%s\"\n", deep.label); SEE("%d", deep.self->color.g); printf("@deep.apply=&add\n");
    SEE("%d", two[1].x); SEE("%g", two[0].y); SEE("%d", grid[1][2][0]); SEE("%d", grid[0][1][1]); SEE("%d", any[n - 1]); printf("@any[4]=%d\n", any[4]); printf("@rows[3][1]=%d\n", rows[3][1]); SEE("%d", tail->count); SEE("%g", tail->items[1]); SEE("%d", heap[2]); SEE("%d", heap[3]); SEE("%d", (*indirect)[2]);
    printf("@c=BLUE\n"); printf("@r=RED\n"); printf("@mode=READ | RUN\n"); printf("@words[1]=\"%s\"\n", words[1]); printf("@words[2]=NULL\n"); printf("@text=\"hey \\\"you\\\"\"\n");
    free(tail); free(heap);
}
int main(int argc, char **argv) {
    integers(); reals(); shapes(5); twice_static(); twice_static(); global++; hidden *= 2; table[1][2] = 60; own += argc; white.g = 1;
    SEE("%d", global); SEE("%g", hidden); SEE("%d", table[1][2]); SEE("%d", table[0][1]); SEE("%d", constant); SEE("%d", own); SEE("%d", white.g); SEE("%d", argc); printf("@argv[1]=\"%s\"\n", argv[1]);
    { int global = 1000; SEE("%d", global); } SEE("%d", add(20, 22)); return 0;
}
