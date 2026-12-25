#include <fcntl.h>
#include <string.h>
#include <unistd.h>

struct node {
  int value;
  struct node *next;
};

int main(void) {
  int f = open("crash.c", O_RDONLY);
  char b[64];
  read(f, b, sizeof b);
  write(1, "looking\n", 8);
  struct node *n = 0;
  return n->next->value;
}
