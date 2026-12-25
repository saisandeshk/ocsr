#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { WIDEST = 1000 };

struct window {
    long width, messages;
    long oldest;            /* the lowest number that is not confirmed: the left edge */
    long next;              /* the lowest number that was not sent */
    bool confirmed[WIDEST]; /* for the numbers from oldest to next - 1; message n has the place n % width */
};

/* Sends what the window allows. */
static void fill(struct window *w)
{
    long under_way = 0;
    for (long n = w->oldest; n < w->next; n++)
        under_way += !w->confirmed[n % w->width];
    while (under_way++ < w->width && w->next <= w->messages) {
        w->confirmed[w->next % w->width] = false;
        printf("send %ld\n", w->next++);
    }
}

static bool is_under_way(const struct window *w, long number)
{
    return number >= w->oldest && number < w->next && !w->confirmed[number % w->width];
}

static void confirm(struct window *w, long number)
{
    w->confirmed[number % w->width] = true;
    /* The edge moves past everything that is confirmed without a gap. */
    while (w->oldest < w->next && w->confirmed[w->oldest % w->width])
        w->oldest++;
}

int main(int argc, char **argv)
{
    if (argc != 3) {
        fprintf(stderr, "usage: window width messages\n");
        return 2;
    }
    struct window w = { .width = atol(argv[1]), .messages = atol(argv[2]), .oldest = 1, .next = 1 };
    if (w.width < 1 || w.width > WIDEST) {
        fprintf(stderr, "window: the width goes from 1 to %d\n", WIDEST);
        return 1;
    }
    char event[16];
    long number;
    fill(&w);
    while (w.oldest <= w.messages && scanf("%15s %ld", event, &number) == 2) {
        if (!is_under_way(&w, number))
            continue;
        if (strcmp(event, "timeout") == 0)
            printf("again %ld\n", number);
        else if (strcmp(event, "ack") == 0)
            confirm(&w, number);
        fill(&w);
    }
    if (w.oldest > w.messages)
        puts("done");
    return 0;
}
