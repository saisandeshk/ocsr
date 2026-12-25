#include <arpa/inet.h>
#include <errno.h>
#include <limits.h>
#include <netinet/in.h>
#include <poll.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>

enum { LARGEST = 2048, WAITING = 64, INSTRUCTIONS = 200 };
#define NEVER LLONG_MAX

struct instruction {
    enum { PASS, DROP, COPY, HOLD, DELAY } what;
    int number, value; /* the value: another number, or milliseconds */
};

struct waiting {
    long long due; /* NEVER while it waits for another datagram */
    int after;     /* the number of that one, or 0 */
    size_t size;
    char data[LARGEST];
};

/* One direction: what comes in at one socket leaves at the other. */
struct way {
    int in, out;
    struct sockaddr_in to;
    struct instruction instructions[INSTRUCTIONS];
    int instruction_count, arrived, waiting_count;
    struct waiting waiting[WAITING]; /* in the order they came */
};

static int cannot(const char *what)
{
    fprintf(stderr, "relay: %s: %s\n", what, strerror(errno));
    return 1;
}

/* Milliseconds that no change of the date touches. */
static long long now(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1000LL + t.tv_nsec / 1000000;
}

static bool read_instruction(const char *text, struct instruction *to)
{
    int end = 0;
    if (sscanf(text, "drop=%d%n", &to->number, &end) == 1)
        to->what = DROP;
    else if (sscanf(text, "copy=%d%n", &to->number, &end) == 1)
        to->what = COPY;
    else if (sscanf(text, "hold=%d,%d%n", &to->number, &to->value, &end) == 2)
        to->what = HOLD;
    else if (sscanf(text, "delay=%d,%d%n", &to->number, &to->value, &end) == 2)
        to->what = DELAY;
    return end > 0 && text[end] == '\0' && to->number > 0 && to->value >= 0;
}

static struct instruction instruction_for(const struct way *w, int number)
{
    for (int i = 0; i < w->instruction_count; i++)
        if (w->instructions[i].number == number)
            return w->instructions[i];
    return (struct instruction){ .what = PASS };
}

/* A datagram that cannot be sent is lost, as on any network. */
static void pass_on(const struct way *w, const char *data, size_t size)
{
    if (w->to.sin_port != 0)
        sendto(w->out, data, size, 0, (const struct sockaddr *)&w->to, sizeof w->to);
}

static void keep(struct way *w, const char *data, size_t size, long long due, int after)
{
    if (w->waiting_count == WAITING)
        return;
    struct waiting *one = &w->waiting[w->waiting_count++];
    one->due = due;
    one->after = after;
    one->size = size;
    memcpy(one->data, data, size);
}

/* The one whose time comes first, or NULL. There are so few that a search does it. */
static struct waiting *first_due(struct way *w)
{
    struct waiting *first = NULL;
    for (struct waiting *one = w->waiting; one < w->waiting + w->waiting_count; one++)
        if (one->due != NEVER && (!first || one->due < first->due))
            first = one;
    return first;
}

static void release(struct way *w)
{
    for (struct waiting *one; (one = first_due(w)) && one->due <= now();) {
        pass_on(w, one->data, one->size);
        w->waiting_count--;
        memmove(one, one + 1, (size_t)(w->waiting + w->waiting_count - one) * sizeof *one);
    }
}

/* Takes one datagram that has come. Returns the port it is from. */
static void take(struct way *w, struct way *back)
{
    char data[LARGEST];
    struct sockaddr_in from;
    socklen_t length = sizeof from;
    ssize_t size = recvfrom(w->in, data, sizeof data, 0, (struct sockaddr *)&from, &length);
    if (size < 0)
        return;
    if (back)
        back->to = from;
    int number = ++w->arrived;
    struct instruction i = instruction_for(w, number);
    switch (i.what) {
    case DROP:
        w->instructions[0].number = 0; /* not again for the next one */
        w->arrived--;
        break;
    case COPY:
        pass_on(w, data, size);
        pass_on(w, data, size);
        break;
    case HOLD:
        keep(w, data, size, NEVER, i.value);
        break;
    case DELAY:
        keep(w, data, size, now() + i.value, 0);
        break;
    case PASS:
        pass_on(w, data, size);
    }
    for (int k = 0; k < w->waiting_count; k++)
        if (w->waiting[k].after == number)
            w->waiting[k].due = 0;
}

int main(int argc, char **argv)
{
    static struct way there, back;
    if (argc < 3) {
        fprintf(stderr, "usage: relay port to-port [instruction]...\n");
        return 2;
    }
    for (int i = 3; i < argc; i++) {
        bool reply = strncmp(argv[i], "reply-", 6) == 0;
        struct way *w = reply ? &back : &there;
        if (w->instruction_count == INSTRUCTIONS ||
            !read_instruction(argv[i] + (reply ? 6 : 0), &w->instructions[w->instruction_count++])) {
            fprintf(stderr, "relay: %s is not an instruction\n", argv[i]);
            return 1;
        }
    }
    struct sockaddr_in here = {
        .sin_family = AF_INET,
        .sin_port = htons(atoi(argv[1])),
        .sin_addr.s_addr = htonl(INADDR_LOOPBACK),
    };
    int front = socket(AF_INET, SOCK_DGRAM, 0), behind = socket(AF_INET, SOCK_DGRAM, 0);
    if (front < 0 || behind < 0 || bind(front, (struct sockaddr *)&here, sizeof here) < 0)
        return cannot(argv[1]);
    there.in = back.out = front;
    there.out = back.in = behind;
    there.to = here;
    there.to.sin_port = htons(atoi(argv[2]));

    for (;;) {
        struct waiting *a = first_due(&there), *b = first_due(&back);
        long long due = a && b ? (a->due < b->due ? a->due : b->due) : a ? a->due : b ? b->due : NEVER;
        long long left = due == NEVER ? -1 : due - now();
        struct pollfd p[2] = { { .fd = front, .events = POLLIN }, { .fd = behind, .events = POLLIN } };
        if (poll(p, 2, due != NEVER && left < 0 ? 0 : (int)left) < 0 && errno != EINTR)
            return cannot("poll");
        if (p[0].revents)
            take(&there, &back);
        if (p[1].revents)
            take(&back, NULL);
        release(&there);
        release(&back);
    }
}
