#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct node { int value; char name[12]; struct node *next; } node;
typedef enum { RED, GREEN } color;
union word { int i; float f; unsigned char bytes[4]; };

static int made = 0;
int limits[3] = { 1, 2, 3 };

node *push(node *head, int value, const char *name)
{
    node *n = malloc(sizeof *n);
    n->value = value;
    strncpy(n->name, name, sizeof n->name - 1);
    n->name[sizeof n->name - 1] = 0;
    n->next = head;
    made++;
    return n;
}

int sum(const node *n)
{
    int total = 0;
    for (const node *p = n; p; p = p->next)
        total += p->value;
    return total;
}

int main(int argc, char **argv)
{
    node *head = NULL;
    const char *names[] = { "one", "two", "three" };
    for (int i = 0; i < 3; i++)
        head = push(head, i + 1, names[i]);
    color c = GREEN;
    union word w = { .f = 1.5f };
    int grid[2][3] = { { 1, 2, 3 }, { 4, 5, 6 } };
    int total = sum(head);
    double half = total / 2.0;
    printf("total %d half %.2f %d %d %d\n", total, half, c, w.i, grid[1][2]);
    return argc > 5 && argv;
}
