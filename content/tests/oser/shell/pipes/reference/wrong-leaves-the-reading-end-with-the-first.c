#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

/* Starts a program with one end of the pipe as its descriptor `as`. The child keeps nothing else of the pipe. */
static pid_t start(char **argv, const int ends[2], int end, int as)
{
    pid_t pid = fork();
    if (pid != 0)
        return pid;
    if (dup2(ends[end], as) < 0)
        _exit(126);
    close(ends[1]);
    if (end == 0)
        close(ends[0]);
    execvp(argv[0], argv);
    fprintf(stderr, "runpipe: %s: %s\n", argv[0], strerror(errno));
    _exit(127);
}

static int status_of(pid_t pid)
{
    int status;
    if (pid < 0)
        return 127;
    while (waitpid(pid, &status, 0) < 0)
        if (errno != EINTR)
            return 127;
    return WIFSIGNALED(status) ? 128 + WTERMSIG(status) : WEXITSTATUS(status);
}

/* Runs two programs at the same time, the output of the first being the input of the second.
   Returns when both have ended, with the status of the second. */
int run_pipe(char **first, char **second)
{
    int ends[2];
    if (pipe(ends) < 0) {
        perror("runpipe: pipe");
        return 1;
    }
    pid_t writer = start(first, ends, 1, STDOUT_FILENO);
    pid_t reader = start(second, ends, 0, STDIN_FILENO);
    /* As long as the parent could write, the reader would never see the end. */
    close(ends[0]);
    close(ends[1]);
    status_of(writer);
    return status_of(reader);
}

int main(void)
{
    char *words[] = { "printf", "one two\n", NULL };
    char *count[] = { "wc", "-w", NULL };
    return run_pipe(words, count);
}
