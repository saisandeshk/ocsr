#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

int main(int argc, char **argv)
{
    if (argc < 2) {
        fprintf(stderr, "usage: run program [argument]...\n");
        return 2;
    }
    (void)argv;
    /* Start argv[1] in a child process, with the arguments after it.
       Wait for it, and print how it ended. */
    return 0;
}
