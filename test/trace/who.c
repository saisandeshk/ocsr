#include <stdio.h>
#include <stdlib.h>
typedef struct node { int value; struct node *next; } node;
int total;
static int twice(int x) { return x * 2; }
static void bump(int *p) {
  *p += 1; // w:c
}
static node *push(node *h, int v) {
  node *n = malloc(sizeof *n);
  n->value = v;
  n->next = h;
  return n;
}
int main(void) {
  int a = twice(4); // w:a
  int b;
  b = twice(a) + twice(1); // w:b
  int c = 5;
  bump(&c);
  node *list = NULL;
  for (int i = 0; i < 3; i++)
    list = push(list, i); // w:list
  int d = 1;
  d = d ? twice(twice(d)) : 0; // w:d
  total = twice(b); // w:total
  int e = 0;
  while (e < 4)
    e++; // w:e
  char s[8];
  snprintf(s, sizeof s, "%d", a); // w:s
  printf("%d %d %d %d %d %s\n", a, b, c, d, e, s); // ask
  return list == NULL;
}
