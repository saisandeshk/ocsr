#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct counts {
    int todo;
};

struct counts *counts_new(size_t buckets)
{
    (void)buckets;
    return NULL;
}

/* One more of this word. The caller reuses the buffer it is in. */
void counts_add(struct counts *t, const char *word)
{
    (void)t, (void)word;
}

/* How often a word was added, 0 if never. */
int counts_get(const struct counts *t, const char *word)
{
    (void)t, (void)word;
    return 0;
}

/* Calls visit once for every word, with the caller's context. */
void counts_each(const struct counts *t,
                 void (*visit)(const char *word, int count, void *context), void *context)
{
    (void)t, (void)visit, (void)context;
}

void counts_free(struct counts *t)
{
    (void)t;
}

int main(void)
{
    /* Read words, count them, and print each with its count. */
    return 0;
}
