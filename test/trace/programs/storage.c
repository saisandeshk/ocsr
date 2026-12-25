// Every place a variable can live in: registers, the frame, inner blocks, statics, the thread's own storage, the heap,
// and the frame of a function around this one.
#include <alloca.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "storage.h"

int zero, one = 1;
static const char *const words[] = {"alpha", "beta", NULL};
_Thread_local int mine = 5;
static _Thread_local struct { int a; long b; } both = {1, 2};
extern int far;
int far = 77;
const double fixed[3] = {0.5, 1.5, 2.5};
volatile int seen;

static int count(void)
{
    static int calls;
    static int last[3] = {1, 2, 3};
    calls++;
    last[calls % 3] += calls;
    mine += calls;
    return calls + last[0];
}

static int shadowed(int x)
{
    int sum = x;
    {
        int x = 10;
        sum += x;
        {
            long x = 100;
            sum += x;
        }
        x++;
        sum += x;
    }
    for (int x = 0; x < 3; x++) {
        int sum2 = sum + x;
        if (x == 1) {
            const char *x = "inner";
            sum2 += x[0];
        }
        sum = sum2;
    }
    return sum + x;
}

static int jumping(int n)
{
    int tries = 0;
again:;
    int fresh;
    if (tries)
        fresh = tries * 2;
    else
        fresh = 0;
    {
        int inside = fresh + 1;
        tries++;
        if (inside < n)
            goto again;
        fresh = inside;
    }
    switch (fresh) {
        int never;
    case 7:
        never = 3;
        fresh += never;
        break;
    default:
        never = 4;
        fresh -= never;
    }
    return fresh;
}

static int nested(int base)
{
    int total = 0;
    int add(int k)
    {
        int here = base + k;
        total += here;
        return here;
    }
    int twice(int (*f)(int), int v) { return f(v) + f(v + 1); }
    int r = twice(add, 3);
    return r + total;
}

static long lengths(int n, int m)
{
    int row[n];
    long grid[n][m];
    char *some = alloca(n * 4);
    for (int i = 0; i < n; i++) {
        row[i] = i * i;
        for (int k = 0; k < m; k++)
            grid[i][k] = i * 10 + k;
    }
    memset(some, 'a', n * 4 - 1);
    some[n * 4 - 1] = 0;
    long sum = 0;
    for (int i = 0; i < n; i++) {
        char part[i + 1];
        for (int k = 0; k <= i; k++)
            part[k] = 'A' + k;
        sum += part[i] + grid[i][m - 1] + row[i];
    }
    return sum + some[0];
}

static int over(int n, int a[static n], int grid[][3], const char *name, int f(int))
{
    int first = a[0] + grid[1][2];
    register int fast = f(first);
    a[0] = 9;
    return fast + name[0];
}
static int plus(int x) { return x + 1; }

static void heap(void)
{
    int *a = malloc(4 * sizeof *a);
    a[1] = 3;
    a = realloc(a, 40 * sizeof *a);
    a[2] = 0;
    int *b = calloc(3, sizeof *b);
    char *s = strdup("copied");
    char *t = strndup("copied", 3);
    struct pair { int x; struct pair *next; } *p = malloc(sizeof *p);
    p->x = 0;
    p->next = NULL;
    free(a);
    int *c = malloc(40 * sizeof *c);
    c[0] = 0;
    c[39] = 1;
    free(b);
    free(s);
    int *d = malloc(3 * sizeof *d);
    d[1] = 2;
    free(t);
    free(p);
    free(c);
    free(d);
}

int main(int argc, char **argv)
{
    int a[2] = {4, 5};
    int grid[2][3] = {{1, 2, 3}, {4, 5, 6}};
    count();
    int r = count() + count();
    r += shadowed(2);
    r += jumping(6);
    r += nested(5);
    r += lengths(4, 3);
    r += over(2, a, grid, "name", plus);
    r += from_header(3) + from_header(4);
    both.b = r;
    seen = argc;
    heap();
    printf("%d %d %d %d %ld %s\n", r, zero, one, far, both.b, words[0]);
    return 0;
}
