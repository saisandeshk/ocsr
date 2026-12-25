#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

/* Runs two programs at the same time, the output of the first being the input of the second.
   Returns when both have ended, with the status of the second. */
int run_pipe(char **first, char **second)
{
    (void)first, (void)second;
    return 0;
}

int main(void)
{
    char *words[] = { "printf", "one two\n", NULL };
    char *count[] = { "wc", "-w", NULL };
    return run_pipe(words, count);
}
