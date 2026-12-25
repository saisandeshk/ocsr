#include <pthread.h>
#include <stdio.h>
#include <unistd.h>

/* Three threads that want the same lock, and keep it while they sleep. */
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static int total;

static void *work(void *name) {
  for (int i = 0; i < 2; i++) {
    pthread_mutex_lock(&lock);
    total++;
    usleep(3000);
    pthread_mutex_unlock(&lock);
  }
  return name;
}

int main(void) {
  pthread_t t[3];
  for (long i = 0; i < 3; i++) pthread_create(&t[i], 0, work, (void *)i);
  for (int i = 0; i < 3; i++) pthread_join(t[i], 0);
  printf("%d\n", total);
  return 0;
}
