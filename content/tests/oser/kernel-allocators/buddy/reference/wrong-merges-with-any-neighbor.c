#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

enum { ORDERS = 48, NONE = -1 };

/* One per page. Only the entry of a block's first page says anything about the block. */
struct page {
    enum { INSIDE, FREE, GRANTED } state;
    unsigned order;
    long prev, next; /* neighbors in the list of free blocks of this order */
};

struct buddy {
    size_t pages;
    unsigned top; /* the order of the whole region */
    long free[ORDERS]; /* the first free block of each order */
    size_t count[ORDERS];
    struct page page[];
};

static void push(struct buddy *b, long first, unsigned order)
{
    struct page *p = &b->page[first];
    p->state = FREE;
    p->order = order;
    p->prev = NONE;
    p->next = b->free[order];
    if (p->next != NONE)
        b->page[p->next].prev = first;
    b->free[order] = first;
    b->count[order]++;
}

static void take(struct buddy *b, long first)
{
    struct page *p = &b->page[first];
    if (p->prev != NONE)
        b->page[p->prev].next = p->next;
    else
        b->free[p->order] = p->next;
    if (p->next != NONE)
        b->page[p->next].prev = p->prev;
    b->count[p->order]--;
    p->state = INSIDE;
}

struct buddy *buddy_new(size_t pages)
{
    struct buddy *b = calloc(1, sizeof *b + pages * sizeof b->page[0]);
    if (!b)
        return NULL;
    b->pages = pages;
    while ((size_t)1 << b->top < pages)
        b->top++;
    for (unsigned order = 0; order < ORDERS; order++)
        b->free[order] = NONE;
    push(b, 0, b->top);
    return b;
}

long buddy_alloc(struct buddy *b, size_t pages)
{
    if (pages == 0 || pages > b->pages)
        return -1;
    unsigned want = 0;
    while ((size_t)1 << want < pages)
        want++;
    unsigned order = want;
    while (order <= b->top && b->free[order] == NONE)
        order++;
    if (order > b->top)
        return -1;
    long first = b->free[order];
    take(b, first);
    while (order > want) {
        order--;
        push(b, first + (1L << order), order); /* the upper half stays free */
    }
    b->page[first].state = GRANTED;
    b->page[first].order = want;
    return first;
}

bool buddy_free(struct buddy *b, long first)
{
    if (first < 0 || (size_t)first >= b->pages || b->page[first].state != GRANTED)
        return false;
    unsigned order = b->page[first].order;
    b->page[first].state = INSIDE;
    for (; order < b->top; order++) {
        long after = first + (1L << order), before = first - (1L << order);
        if ((size_t)after < b->pages && b->page[after].state == FREE && b->page[after].order == order) {
            take(b, after);
        } else if (before >= 0 && b->page[before].state == FREE && b->page[before].order == order) {
            take(b, before);
            first = before;
        } else
            break;
    }
    push(b, first, order);
    return true;
}

size_t buddy_free_blocks(const struct buddy *b, unsigned order)
{
    return order < ORDERS ? b->count[order] : 0;
}

void buddy_delete(struct buddy *b)
{
    free(b);
}

static void report(const struct buddy *b)
{
    for (unsigned order = 0; order <= b->top; order++)
        printf("  %zu of %lu", buddy_free_blocks(b, order), 1UL << order);
    putchar('\n');
}

int main(void)
{
    struct buddy *b = buddy_new(8);
    if (!b)
        return 1;
    long a = buddy_alloc(b, 3);
    printf("three pages start at %ld, free blocks:", a);
    report(b);
    buddy_free(b, a);
    printf("after giving them back:");
    report(b);
    buddy_delete(b);
    return 0;
}
