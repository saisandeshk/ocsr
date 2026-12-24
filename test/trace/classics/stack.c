#include <stdio.h>
#include <stdlib.h>

struct stack {
    int *items;
    int count, room;
};

static void push(struct stack *s, int x)
{
    if (s->count == s->room) {
        s->room = s->room ? s->room * 2 : 2;
        s->items = realloc(s->items, s->room * sizeof *s->items);
    }
    s->items[s->count++] = x;
}

static int pop(struct stack *s)
{
    return s->items[--s->count];
}

int main(void)
{
    struct stack s = { 0 };
    for (int i = 1; i <= 5; i++)
        push(&s, i * 10);
    int top = pop(&s);
    int *last = &s.items[s.count - 1];
    free(s.items);
    printf("%d\n", top);
    return last == NULL;
}
