#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct entry {
    char *word;
    int count;
    struct entry *next;
};

struct counts {
    struct entry **buckets;
    size_t room;
};

static size_t hash(const char *s)
{
    size_t h = 1469598103934665603u;
    while (*s)
        h = (h ^ (unsigned char)*s++) * 1099511628211u;
    return h;
}

struct counts *counts_new(size_t buckets)
{
    struct counts *t = malloc(sizeof *t);
    if (!t)
        return NULL;
    t->room = buckets ? buckets : 1;
    t->buckets = calloc(t->room, sizeof *t->buckets);
    if (!t->buckets) {
        free(t);
        return NULL;
    }
    return t;
}

static struct entry *find(const struct counts *t, const char *word)
{
    for (struct entry *e = t->buckets[hash(word) % t->room]; e; e = e->next)
        if (hash(e->word) % t->room == hash(word) % t->room)
            return e;
    return NULL;
}

void counts_add(struct counts *t, const char *word)
{
    struct entry *e = find(t, word);
    if (e) {
        e->count++;
        return;
    }
    size_t length = strlen(word) + 1;
    e = malloc(sizeof *e);
    if (!e)
        abort();
    e->word = malloc(length);
    if (!e->word)
        abort();
    memcpy(e->word, word, length);
    e->count = 1;
    struct entry **bucket = &t->buckets[hash(word) % t->room];
    e->next = *bucket;
    *bucket = e;
}

int counts_get(const struct counts *t, const char *word)
{
    const struct entry *e = find(t, word);
    return e ? e->count : 0;
}

void counts_each(const struct counts *t, void (*visit)(const char *word, int count, void *context), void *context)
{
    for (size_t i = 0; i < t->room; i++)
        for (const struct entry *e = t->buckets[i]; e; e = e->next)
            visit(e->word, e->count, context);
}

void counts_free(struct counts *t)
{
    if (!t)
        return;
    for (size_t i = 0; i < t->room; i++)
        for (struct entry *e = t->buckets[i], *next; e; e = next) {
            next = e->next;
            free(e->word);
            free(e);
        }
    free(t->buckets);
    free(t);
}

static void print(const char *word, int count, void *context)
{
    (void)context;
    printf("%s %d\n", word, count);
}

static void tally(const char *word, int count, void *context)
{
    (void)word, (void)count;
    ++*(size_t *)context;
}

int main(void)
{
    struct counts *t = counts_new(1024);
    char word[256];
    size_t distinct = 0;
    while (scanf("%255s", word) == 1)
        counts_add(t, word);
    counts_each(t, print, NULL);
    counts_each(t, tally, &distinct);
    printf("%zu distinct\n", distinct);
    counts_free(t);
    return 0;
}
