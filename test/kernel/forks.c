#include <unistd.h>

/* Starts processes for ever. They wait, so that they are all there when it is stopped. */
int main(void) {
  for (;;) {
    if (!fork()) {
      pause();
      _exit(0);
    }
    usleep(500);
  }
}
