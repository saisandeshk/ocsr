#include <errno.h>
#include <signal.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/select.h>
#include <time.h>

static volatile sig_atomic_t reload, stop;

static void note(int signal)
{
    if (signal == SIGHUP)
        reload = 1;
    else
        stop = 1;
}

/* The number in the file, or 0 when there is no good one. */
static long read_interval(const char *path)
{
    char text[32];
    FILE *f = fopen(path, "r");
    if (!f)
        return 0;
    const bool there = fgets(text, sizeof text, f);
    fclose(f);
    char *end;
    const long interval = there ? strtol(text, &end, 10) : 0;
    return interval >= 1 && interval <= 1000000 && (*end == '\n' || *end == '\0') ? interval : 0;
}

/* The time that is left until `end`, and nothing less than zero. */
static struct timespec until(struct timespec end)
{
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    long long left = (end.tv_sec - now.tv_sec) * 1000000000LL + end.tv_nsec - now.tv_nsec;
    if (left < 0)
        left = 0;
    return (struct timespec){ .tv_sec = left / 1000000000, .tv_nsec = left % 1000000000 };
}

static struct timespec in(long milliseconds)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    t.tv_nsec += milliseconds % 1000 * 1000000;
    t.tv_sec += milliseconds / 1000 + t.tv_nsec / 1000000000;
    t.tv_nsec %= 1000000000;
    return t;
}

int main(int argc, char **argv)
{
    if (argc != 2) {
        fprintf(stderr, "usage: worker FILE\n");
        return 1;
    }
    setvbuf(stdout, NULL, _IOLBF, 0);

    /* Both signals stay blocked all the time but in pselect. So none can come between the look at the flags and the wait. */
    sigset_t both, before;
    sigemptyset(&both);
    sigaddset(&both, SIGHUP);
    sigaddset(&both, SIGTERM);
    struct sigaction action = { .sa_handler = note, .sa_mask = both };
    if (sigprocmask(SIG_BLOCK, &both, &before) < 0 || sigaction(SIGHUP, &action, NULL) < 0 || sigaction(SIGTERM, &action, NULL) < 0) {
        perror("worker");
        return 1;
    }

    long interval = read_interval(argv[1]);
    if (!interval) {
        fprintf(stderr, "worker: no number from 1 to 1000000 in %s\n", argv[1]);
        return 1;
    }
    printf("interval %ld\n", interval);
    struct timespec next = in(interval);
    for (unsigned long number = 1;;) {
        const struct timespec left = until(next);
        int woken;
        struct timespec rest = left;
        sigprocmask(SIG_SETMASK, &before, NULL);
        while ((woken = nanosleep(&rest, &rest)) < 0 && errno == EINTR && !stop)
            ;
        sigprocmask(SIG_BLOCK, &both, NULL);
        if (woken < 0 && errno != EINTR) {
            perror("worker");
            return 1;
        }
        if (stop)
            break;
        if (reload) {
            reload = 0; /* before the file is read: another change has another signal */
            const long fresh = read_interval(argv[1]);
            if (fresh)
                interval = fresh;
            else
                fprintf(stderr, "worker: no number from 1 to 1000000 in %s, so the interval stays\n", argv[1]);
            printf("interval %ld\n", interval);
            next = in(interval);
        } else if (woken == 0) {
            printf("status %lu\n", number++);
            next = in(interval);
        }
    }
    printf("stopped\n");
    return 0;
}
