#include <pthread.h>
#include <stdio.h>
#include <unistd.h>

static pthread_mutex_t forks[2] = { PTHREAD_MUTEX_INITIALIZER, PTHREAD_MUTEX_INITIALIZER };

static void *dine(void *arg)
{
    long me = (long)arg;
    pthread_mutex_lock(&forks[me]);
    usleep(50000);
    pthread_mutex_lock(&forks[1 - me]);
    printf("%ld eats\n", me);
    pthread_mutex_unlock(&forks[1 - me]);
    pthread_mutex_unlock(&forks[me]);
    return NULL;
}

int main(void)
{
    pthread_t t[2];
    for (long i = 0; i < 2; i++) pthread_create(&t[i], NULL, dine, (void *)i);
    for (int i = 0; i < 2; i++) pthread_join(t[i], NULL);
    puts("done");
    return 0;
}
