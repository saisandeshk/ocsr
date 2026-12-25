#include <fcntl.h>
#include <stdio.h>
#include <sys/wait.h>
#include <unistd.h>

int main(void) {
  int f = open("notes.txt", O_RDWR | O_CREAT, 0644);
  write(f, "say \"hi\"\n\001\303\251\n", 13);
  int p[2];
  pipe(p);
  if (!fork()) {
    dup2(p[1], 1);
    close(p[0]);
    close(p[1]);
    execlp("ls", "ls", (char *)0);
  }
  if (!fork()) {
    dup2(p[0], 0);
    close(p[0]);
    close(p[1]);
    execlp("wc", "wc", (char *)0);
  }
  close(p[0]);
  close(p[1]);
  wait(0);
  wait(0);
  open("/no/such", O_RDONLY);
  printf("done");
}
