#include <fcntl.h>
#include <stdlib.h>
#include <unistd.h>

/* Copies its own first bytes, one at a time: two calls for every byte. */
int main(int argc, char **argv) {
  int most = argc > 1 ? atoi(argv[1]) : 20000;
  int from = open("/proc/self/exe", O_RDONLY);
  int to = open("copy.out", O_WRONLY | O_CREAT | O_TRUNC, 0644);
  char c;
  for (int i = 0; i < most && read(from, &c, 1) == 1; i++)
    write(to, &c, 1);
  close(to);
  return 0;
}
