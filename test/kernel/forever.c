#include <fcntl.h>
#include <unistd.h>

/* Asks the kernel for ever, and never waits. */
int main(void) {
  int f = open("/dev/zero", O_RDONLY);
  int g = open("/dev/null", O_WRONLY);
  char b[512];
  for (;;) write(g, b, read(f, b, sizeof b));
}
