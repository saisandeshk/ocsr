#include <stdio.h>
#include <sys/wait.h>
#include <unistd.h>

int main(void)
{
    int x = 1;
    pid_t pid = fork();
    if (pid == 0) {
        x = 2;
        printf("child x %d\n", x);
        fflush(stdout);
        sleep(30);
        _exit(3);
    }
    int status = 0;
    usleep(100000);
    printf("parent of a child\n");
    waitpid(pid, &status, WNOHANG);
    return x;
}
