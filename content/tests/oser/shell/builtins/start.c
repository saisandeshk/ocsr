#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

struct shell {
    bool done; /* set by exit */
};

/* A built-in gets its words, words[0] being its own name. */
typedef void builtin(struct shell *shell, int count, char **words);

static void run_exit(struct shell *shell, int count, char **words)
{
    (void)shell, (void)count, (void)words;
}

static const struct {
    const char *name;
    builtin *run;
} table[] = {
    { "exit", run_exit },
};

int main(void)
{
    struct shell shell = { .done = false };
    char *line = NULL;
    size_t room = 0;
    while (!shell.done && getline(&line, &room, stdin) > 0) {
        /* Split the line into words, find the first in the table and call it. */
        (void)table;
    }
    free(line);
    return 0;
}
