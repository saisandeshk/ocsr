#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define BUCKETS 7

struct entry {
    char *key;
    int value;
    struct entry *next;
};

struct table {
    struct entry *buckets[BUCKETS];
    int count;
};

static unsigned hash(const char *s)
{
    unsigned h = 5381;
    while (*s)
        h = h * 33 + (unsigned char)*s++;
    return h % BUCKETS;
}

static void put(struct table *t, const char *key, int value)
{
    unsigned h = hash(key);
    for (struct entry *e = t->buckets[h]; e; e = e->next)
        if (!strcmp(e->key, key)) {
            e->value = value;
            return;
        }
    struct entry *e = malloc(sizeof *e);
    e->key = strdup(key);
    e->value = value;
    e->next = t->buckets[h];
    t->buckets[h] = e;
    t->count++;
}

int main(void)
{
    struct table ages = { 0 };
    const char *names[] = { "ada", "bob", "cyd", "dan", "eve", "fay", "gus", "hal" };
    for (int i = 0; i < 8; i++)
        put(&ages, names[i], 20 + i);
    put(&ages, "bob", 99);
    printf("%d people\n", ages.count);
    return 0;
}
