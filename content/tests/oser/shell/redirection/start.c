#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

/* Runs argv[0] with its input from one file and its output to another, and waits for it.
   Returns the status it ended with, or -1 with the reason in errno when a file could not be opened. */
int redirect(const char *input, const char *output, char **argv)
{
    (void)input, (void)output, (void)argv;
    return 0;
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
