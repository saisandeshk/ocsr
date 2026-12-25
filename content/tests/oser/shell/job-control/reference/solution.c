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

/* What the keys and the terminal send. The shell ignores them, a job does not. */
static const int signals[] = { SIGINT, SIGQUIT, SIGTSTP, SIGTTIN, SIGTTOU };

static void on_signals(void (*reaction)(int))
{
    for (size_t i = 0; i < sizeof signals / sizeof *signals; i++)
        signal(signals[i], reaction);
}

/* The one job. Its first process has the number of its group; 0 means that there is none. */
static pid_t job;

/* Cuts the line into words, with NULL after the last. Returns how many there are. */
static int split(char *line, char **words)
{
    int n = 0;
    for (char *w = strtok(line, " \t\n"); w && n < MOST_WORDS - 1; w = strtok(NULL, " \t\n"))
        words[n++] = w;
    words[n] = NULL;
    return n;
}

/* Waits until the job in front ends or stops, and takes the terminal back. */
static void watch(void)
{
    int status = 0;
    pid_t seen;
    do
        seen = waitpid(job, &status, WUNTRACED);
    while (seen < 0 && errno == EINTR);
    tcsetpgrp(STDIN_FILENO, getpgrp());
    if (seen > 0 && WIFSTOPPED(status))
        printf("\nstopped\n");
    else
        job = 0;
}

static void start(char **words)
{
    pid_t pid = fork();
    if (pid < 0) {
        perror("fork");
        return;
    }
    if (pid == 0) {
        /* Both sides do this, so that it is done before either goes on. */
        setpgid(0, 0);
        tcsetpgrp(STDIN_FILENO, getpid());
        on_signals(SIG_DFL);
        execvp(words[0], words);
        fprintf(stderr, "%s: %s\n", words[0], strerror(errno));
        _exit(127);
    }
    setpgid(pid, pid);
    tcsetpgrp(STDIN_FILENO, pid);
    job = pid;
    watch();
}

static void go_on(bool in_front)
{
    if (!job) {
        fprintf(stderr, "there is no job\n");
        return;
    }
    if (in_front)
        tcsetpgrp(STDIN_FILENO, job);
    kill(-job, SIGCONT);
    if (in_front)
        watch();
}

/* Notices a job that has ended in the background. */
static void collect(void)
{
    int status;
    if (job && waitpid(job, &status, WNOHANG) == job) {
        printf("done\n");
        job = 0;
    }
}

int main(void)
{
    char *line = NULL, *words[MOST_WORDS];
    size_t room = 0;
    on_signals(SIG_IGN);
    for (;;) {
        collect();
        printf("$ ");
        fflush(stdout);
        if (getline(&line, &room, stdin) < 0)
            break;
        if (split(line, words) == 0)
            continue;
        if (strcmp(words[0], "exit") == 0)
            break;
        if (strcmp(words[0], "fg") == 0)
            go_on(true);
        else if (strcmp(words[0], "bg") == 0)
            go_on(false);
        else
            start(words);
    }
    free(line);
    return 0;
}
