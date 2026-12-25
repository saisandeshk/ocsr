#include <errno.h>
#include <signal.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <unistd.h>

/* The number in the file, in milliseconds, or -1 when there is none that can be used. */
static long read_interval(const char *path)
{
    (void)path;
    return -1;
}

int main(int argc, char **argv)
{
    if (argc != 2) {
        fprintf(stderr, "usage: signals file\n");
        return 2;
    }
    long interval = read_interval(argv[1]);

    /* Say that you are working once in every interval.
       SIGHUP asks for the file to be read again, SIGTERM for the end. */
    printf("interval %ld\n", interval);
    return 0;
}
