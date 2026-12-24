// Every shape a function's frame can take: what is passed on the stack, places at round addresses (which AVX and _Alignas
// ask for), lengths only the program knows, and frames of many pages. Each function prints its own variables.
#include <stdio.h>
#define SEE(f, x) printf("@" #x "=" f "\n", x)

struct big { long part[5]; };

static void leaf(void)
{
    puts("leaf");
}

static int passed(int a, int b, int c, int d, int e, int f, int g, long h, struct big s)
{
    SEE("%d", a); SEE("%d", f); SEE("%d", g); SEE("%ld", h); SEE("%ld", s.part[4]);
    g++;
    SEE("%d", g);
    leaf();
    return a + b + c + d + e + f + g;
}

static int rounded(int a, int b, int c, int d, int e, int f, int g, struct big s)
{
    _Alignas(64) int wide[4] = {a, b, g, 40};
    int sum = c + d + e + f;
    SEE("%d", a); SEE("%d", g); SEE("%ld", s.part[1]); SEE("%d", wide[2]); SEE("%d", wide[3]); SEE("%d", sum);
    leaf();
    return sum;
}

static int counted(int n, int b, int c, int d, int e, int f, int g)
{
    _Alignas(32) int wide[8] = {n, g};
    int any[n];
    for (int i = 0; i < n; i++)
        any[i] = i * g + b + c + d + e + f;
    SEE("%d", n); SEE("%d", g); SEE("%d", wide[1]); SEE("%d", any[2]); SEE("%d", any[4]);
    leaf();
    return any[0] + wide[0];
}

static int paged(int a)
{
    _Alignas(32) int pages[3000];
    pages[0] = a, pages[1] = a + 1;
    SEE("%d", a); SEE("%d", pages[0]); SEE("%d", pages[1]);
    leaf();
    return pages[0];
}

static int looped(int a)
{
    _Alignas(32) char many[200000];
    many[3] = a;
    SEE("%d", a); SEE("%d", many[3]);
    leaf();
    return many[3];
}

static int zeroed(int a)
{
    struct { long part[7]; int count; } all = {0};
    const char *names[] = {"ada", "bob", "cyd", "dan", "eve", "fay", "gus", "hal"};
    all.part[3] = a;
    SEE("%d", a); SEE("%ld", all.part[3]); SEE("%ld", all.part[6]); SEE("\"%s\"", names[7]);
    leaf();
    return all.count;
}

int main(void)
{
    struct big s = {{10, 20, 30, 40, 50}};
    int sum = passed(1, 2, 3, 4, 5, 6, 7, 8, s);
    sum += rounded(1, 2, 3, 4, 5, 6, 7, s);
    sum += counted(5, 2, 3, 4, 5, 6, 7);
    sum += paged(11) + looped(12) + zeroed(13);
    SEE("%d", sum); SEE("%ld", s.part[4]);
    return 0;
}
