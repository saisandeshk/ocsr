#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

/* Makes a descriptor known under another number, and only under that one. */
static void move(int fd, int to)
{
    if (fd == to)
        return;
    if (dup2(fd, to) < 0)
        _exit(126);
    close(fd);
}

static int status_of(pid_t pid)
{
    int status;
    while (waitpid(pid, &status, 0) < 0)
        if (errno != EINTR)
            return 127;
    return WIFSIGNALED(status) ? 128 + WTERMSIG(status) : WEXITSTATUS(status);
}

static int cannot(const char *what)
{
    int why = errno;
    fprintf(stderr, "redirect: %s: %s\n", what, strerror(why));
    return why;
}

/* Runs argv[0] with its input from one file and its output to another, and waits for it.
   Returns the status it ended with, or -1 with the reason in errno when a file could not be opened. */
int redirect(const char *input, const char *output, char **argv)
{
    int result = -1, why = 0;
    int in = open(input, O_RDONLY);
    if (in < 0) {
        why = cannot(input);
        goto done;
    }
    int out = open(output, O_WRONLY | O_CREAT | O_TRUNC, 0666);
    if (out < 0) {
        why = cannot(output);
        goto close_input;
    }
    pid_t pid = fork();
    if (pid < 0) {
        why = cannot("fork");
        goto close_output;
    }
    if (pid == 0) {
        move(in, STDIN_FILENO);
        move(out, STDOUT_FILENO);
        execvp(argv[0], argv);
        cannot(argv[0]);
        _exit(127);
    }
    result = status_of(pid);
close_output:
    close(out);
close_input:
    close(in);
done:
    if (result < 0)
        errno = why;
    return result;
}

int main(int argc, char **argv)
{
    if (argc < 4) {
        fprintf(stderr, "usage: redirect input output program [argument]...\n");
        return 2;
    }
    int status = redirect(argv[1], argv[2], argv + 3);
    return status < 0 ? 1 : status;
}
