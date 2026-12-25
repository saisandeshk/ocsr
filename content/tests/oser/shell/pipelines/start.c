#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

struct shell {
    bool done;   /* set by exit */
    bool traces; /* started with -t */
};

int main(int argc, char **argv)
{
    struct shell shell = { .traces = argc > 1 && strcmp(argv[1], "-t") == 0 };
    char *line = NULL;
    size_t room = 0;
    while (!shell.done && getline(&line, &room, stdin) > 0) {
        /* Parse the line. Then run the built-in here, or the programs in children. */
    }
    free(line);
    return 0;
}
