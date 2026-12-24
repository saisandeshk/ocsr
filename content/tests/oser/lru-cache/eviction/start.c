#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>

struct lru_counts {
    long hits, misses, evictions;
};

struct lru {
    int todo;
};

/* Empty, with room for this many records, at least one. NULL when there is no memory. */
struct lru *lru_new(size_t capacity)
{
    (void)capacity;
    return NULL;
}

/* Adds the key or gives it a new value. False when there is no memory: then nothing has changed. */
bool lru_put(struct lru *c, const char *key, int value)
{
    (void)c, (void)key, (void)value;
    return false;
}

/* False when the key is not there. */
bool lru_get(struct lru *c, const char *key, int *value)
{
    (void)c, (void)key, (void)value;
    return false;
}

bool lru_delete(struct lru *c, const char *key)
{
    (void)c, (void)key;
    return false;
}

struct lru_counts lru_counts(const struct lru *c)
{
    (void)c;
    return (struct lru_counts){ 0, 0, 0 };
}

void lru_free(struct lru *c)
{
    (void)c;
}

int main(int argc, char **argv)
{
    /* ./lru <capacity>, then one command per line of standard input. */
    (void)argc, (void)argv;
    return 0;
}
