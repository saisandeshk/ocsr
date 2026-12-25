#include <errno.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

#define MOST_WORDS 128

struct shell {
    bool done; /* set by exit */
};

/* A built-in gets its words, words[0] being its own name. How many there must be stands in the table. */
typedef void builtin(struct shell *shell, char **words);

static void cannot(const char *command, const char *what, const char *why)
{
    fprintf(stderr, "%s: %s: %s\n", command, what, why);
}

static void run_cd(struct shell *shell, char **words)
{
    (void)shell;
    pid_t pid = fork();
    if (pid == 0) {
        if (chdir(words[1]) < 0)
            cannot("cd", words[1], strerror(errno));
        _exit(0);
    }
    waitpid(pid, NULL, 0);
}

static void run_pwd(struct shell *shell, char **words)
{
    (void)shell, (void)words;
    char *here = getcwd(NULL, 0);
    if (here)
        puts(here);
    else
        perror("pwd");
    free(here);
}

/* setenv copies both words, so the line they are in can be used again. */
static void run_set(struct shell *shell, char **words)
{
    (void)shell;
    if (setenv(words[1], words[2], 1) < 0)
        cannot("set", words[1], strerror(errno));
}

static void run_get(struct shell *shell, char **words)
{
    (void)shell;
    const char *value = getenv(words[1]);
    if (value)
        puts(value);
    else
        cannot("get", words[1], "not set");
}

static void run_exit(struct shell *shell, char **words)
{
    (void)words;
    shell->done = true;
}

static const struct {
    const char *name;
    int count;
    builtin *run;
} table[] = {
    { "cd", 2, run_cd }, { "pwd", 1, run_pwd }, { "set", 3, run_set }, { "get", 2, run_get }, { "exit", 1, run_exit },
};

/* Cuts the line into words. Returns how many there are. */
static int split(char *line, char **words)
{
    int n = 0;
    for (char *w = strtok(line, " \t\n"); w && n < MOST_WORDS; w = strtok(NULL, " \t\n"))
        words[n++] = w;
    return n;
}

static void run(struct shell *shell, int count, char **words)
{
    for (size_t i = 0; i < sizeof table / sizeof *table; i++)
        if (strcmp(table[i].name, words[0]) == 0) {
            if (table[i].count == count)
                table[i].run(shell, words);
            else
                fprintf(stderr, "%s: takes %d words after it\n", words[0], table[i].count - 1);
            return;
        }
    fprintf(stderr, "%s: no such command\n", words[0]);
}

int main(void)
{
    struct shell shell = { .done = false };
    char *line = NULL, *words[MOST_WORDS];
    size_t room = 0;
    while (!shell.done) {
        if (isatty(STDIN_FILENO))
            fputs("$ ", stderr);
        if (getline(&line, &room, stdin) < 0)
            break;
        int count = split(line, words);
        if (count > 0)
            run(&shell, count, words);
    }
    free(line);
    return 0;
}
