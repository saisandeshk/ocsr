#include <stdio.h>
#include <stdlib.h>

struct item { int id; struct item *prev, *next; };
struct queue { struct item *head, *tail; int size; };

static void append(struct queue *q, int id)
{
    struct item *it = malloc(sizeof *it);
    *it = (struct item){ .id = id, .prev = q->tail };
    if (q->tail) q->tail->next = it; else q->head = it;
    q->tail = it;
    q->size++;
}

static void drop(struct queue *q, struct item *it)
{
    if (it->prev) it->prev->next = it->next; else q->head = it->next;
    if (it->next) it->next->prev = it->prev; else q->tail = it->prev;
    free(it);
    q->size--;
}

int main(void)
{
    struct queue q = { 0 };
    for (int i = 1; i < 5; i++) append(&q, i);
    drop(&q, q.head->next);
    q.tail->next = q.head;
    printf("%d\n", q.size);
    return 0;
}
