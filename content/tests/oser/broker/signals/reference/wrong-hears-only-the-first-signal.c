#include <errno.h>
#include <signal.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <unistd.h>

static volatile sig_atomic_t reload, stop;

static void on_signal(int number)
{
    if (number == SIGHUP)
        reload = 1;
    else
        stop = 1;
}

/* The number in the file, in milliseconds, or -1 when there is none that can be used. */
static long read_interval(const char *path)
{
    char text[32];
    FILE *f = fopen(path, "r");
    if (!f) {
        perror(path);
        return -1;
    }
    size_t size = fread(text, 1, sizeof text - 1, f);
    fclose(f);
    text[size] = '\0';

    char *end;
    long interval = strtol(text, &end, 10);
    if (end == text || (*end != '\0' && *end != '\n') || interval < 1 || interval > 1000000) {
        fprintf(stderr, "%s: a number of milliseconds is expected\n", path);
        return -1;
    }
    return interval;
}

static struct timespec now(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t;
}

static struct timespec later(struct timespec t, long ms)
{
    t.tv_sec += ms / 1000;
    t.tv_nsec += ms % 1000 * 1000000;
    if (t.tv_nsec >= 1000000000) {
        t.tv_nsec -= 1000000000;
        t.tv_sec++;
    }
    return t;
}

/* How long it is until then. Zero when that has passed. */
static struct timespec until(struct timespec then)
{
    struct timespec t = now(), left = { then.tv_sec - t.tv_sec, then.tv_nsec - t.tv_nsec };
    if (left.tv_nsec < 0) {
        left.tv_nsec += 1000000000;
        left.tv_sec--;
    }
    return left.tv_sec < 0 ? (struct timespec){ 0, 0 } : left;
}

int main(int argc, char **argv)
{
    if (argc != 2) {
        fprintf(stderr, "usage: signals file\n");
        return 2;
    }
    setvbuf(stdout, NULL, _IOLBF, 0);

    /* Both signals stay blocked while the program works, and are let in only by the call that waits. So none can come
       between a look at the flags and going to sleep, where it would be noticed one interval too late. */
    sigset_t ours, before;
    sigemptyset(&ours);
    sigaddset(&ours, SIGHUP);
    sigaddset(&ours, SIGTERM);
    sigprocmask(SIG_BLOCK, &ours, &before);

    struct sigaction action = { .sa_handler = on_signal, .sa_flags = SA_RESETHAND };
    sigemptyset(&action.sa_mask);
    if (sigaction(SIGHUP, &action, NULL) || sigaction(SIGTERM, &action, NULL)) {
        perror("sigaction");
        return 1;
    }

    long interval = read_interval(argv[1]);
    if (interval < 0)
        return 1;
    printf("interval %ld\n", interval);

    struct timespec next = later(now(), interval);
    while (!stop) {
        struct timespec left = until(next);
        if (left.tv_sec == 0 && left.tv_nsec == 0) {
            printf("working\n");
            next = later(now(), interval);
            continue;
        }
        /* Lets the signals in and goes to sleep, in one step. */
        if (pselect(0, NULL, NULL, NULL, &left, &before) < 0 && errno != EINTR) {
            perror("pselect");
            return 1;
        }
        if (reload) {
            reload = 0;
            long fresh = read_interval(argv[1]);
            if (fresh > 0) {
                interval = fresh;
                next = later(now(), interval);
                printf("interval %ld\n", interval);
            }
        }
    }
    printf("stopped\n");
    return 0;
}
