#define _GNU_SOURCE
#include <errno.h>
#include <signal.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <termios.h>
#include <unistd.h>

#define MOST_WORDS 64

/* Cuts the line into words, with NULL after the last. Returns how many there are. */
static int split(char *line, char **words)
{
    int n = 0;
    for (char *w = strtok(line, " \t\n"); w && n < MOST_WORDS - 1; w = strtok(NULL, " \t\n"))
        words[n++] = w;
    words[n] = NULL;
    return n;
}

int main(void)
{
    char *line = NULL, *words[MOST_WORDS];
    size_t room = 0;
    for (;;) {
        printf("$ ");
        fflush(stdout);
        if (getline(&line, &room, stdin) < 0)
            break;
        if (split(line, words) == 0)
            continue;
        if (strcmp(words[0], "exit") == 0)
            break;
        /* Run it as a job, or do what bg and fg say. */
    }
    free(line);
    return 0;
}
