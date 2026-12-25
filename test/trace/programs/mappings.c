// Memory that comes from the system, goes back to it and comes again at the same address: nothing of before is in it.
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>

enum { LARGE = 1 << 19, PAGE = 4096 };
typedef struct node { int value; struct node *next; } node;

static int *map(size_t size) { return mmap(NULL, size, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0); }

static int again(void) {
    int *p = map(PAGE);
    p[0] = 5;
    p[1000] = 6;
    munmap(p, PAGE);
    int *q = map(PAGE);
    int same = p == q;
    int sum = q[0] + q[1000];
    q[1] = 7;
    munmap(q, PAGE);
    return same * 10 + sum;
}
static int large(void) {
    int *p = calloc(LARGE, 1);
    p[0] = 1;
    p[5] = 2;
    free(p);
    int *q = calloc(LARGE, 1);
    int sum = q[0] + q[5];
    q[2] = 3;
    free(q);
    int *r = malloc(LARGE);
    r[1] = 4;
    sum += r[1];
    r = realloc(r, 2 * LARGE);
    r[3] = 5;
    sum += r[1] + r[3];
    free(r);
    return sum;
}
static int pieces(void) {
    char *p = (char *)map(4 * PAGE);
    p[0] = 'a';
    p[PAGE] = 'b';
    p[2 * PAGE] = 'c';
    p[3 * PAGE] = 'd';
    munmap(p, PAGE);
    p += PAGE;
    p[1] = 'x';
    munmap(p + PAGE, PAGE);
    char *last = p + 2 * PAGE;
    last[1] = 'y';
    int sum = p[0] + p[1] + last[0] + last[1];
    munmap(p, 3 * PAGE);
    return sum;
}
static int moved(void) {
    int *p = map(PAGE);
    p[3] = 9;
    p = mremap(p, PAGE, 3 * PAGE, MREMAP_MAYMOVE);
    p[4] = 1;
    int sum = p[3] + p[4];
    p = mremap(p, 3 * PAGE, PAGE, 0);
    sum += p[3];
    munmap(p, PAGE);
    return sum;
}
static int arena(void) {
    char *base = (char *)map(16 * PAGE);
    size_t used = 0;
    node *head = NULL;
    for (int i = 0; i < 3; i++) {
        node *n = (node *)(base + used);
        used += sizeof *n;
        n->value = i;
        n->next = head;
        head = n;
    }
    int sum = 0;
    for (node *n = head; n; n = n->next) sum = sum * 10 + n->value;
    munmap(base, 16 * PAGE);
    return sum;
}
int main(void) {
    int a = again();
    int b = large();
    int c = pieces();
    int d = moved();
    int e = arena();
    printf("%d %d %d %d %d\n", a, b, c, d, e);
    return 0;
}
