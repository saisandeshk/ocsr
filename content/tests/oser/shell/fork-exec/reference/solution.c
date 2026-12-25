#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

/* Starts a program. Returns its PID, or -1 with the reason in errno. */
static pid_t launch(char **argv)
{
    /* The child reports a failed exec through this pipe. A successful exec closes it. */
    int report[2];
    if (pipe2(report, O_CLOEXEC) < 0)
        return -1;
    pid_t pid = fork();
    if (pid == 0) {
        execvp(argv[0], argv);
        if (write(report[1], &errno, sizeof errno) < 0)
            _exit(126);
        _exit(127);
    }
    int why = errno;
    close(report[1]);
    if (pid > 0 && read(report[0], &why, sizeof why) == sizeof why) {
        waitpid(pid, NULL, 0);
        pid = -1;
    }
    close(report[0]);
    errno = why;
    return pid;
}

int main(int argc, char **argv)
{
    if (argc < 2) {
        fprintf(stderr, "usage: run program [argument]...\n");
        return 2;
    }
    pid_t pid = launch(argv + 1);
    if (pid < 0) {
        fprintf(stderr, "run: %s: %s\n", argv[1], strerror(errno));
        return 1;
    }
    int status;
    while (waitpid(pid, &status, 0) < 0)
        if (errno != EINTR) {
            perror("run: waitpid");
            return 1;
        }
    if (WIFSIGNALED(status))
        printf("signal %d\n", WTERMSIG(status));
    else
        printf("exit %d\n", WEXITSTATUS(status));
    return 0;
}
