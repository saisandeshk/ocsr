#include <stdbool.h>
#include <stddef.h>

struct arena;
struct freelist;

struct allocator_ops {
    void *(*allocate)(void *context, size_t bytes, size_t alignment);
    void (*release)(void *context, void *block); /* NULL when only the owner can release */
};

struct allocator {
    const struct allocator_ops *ops;
    void *context;
    size_t exact;     /* the only size it hands out, or 0 for any */
    size_t alignment; /* the largest it supports */
};

struct allocator arena_allocator(struct arena *a)
{
    (void)a;
    return (struct allocator){ 0 };
}

struct allocator freelist_allocator(struct freelist *f)
{
    (void)f;
    return (struct allocator){ 0 };
}

struct pool {
    int todo;
};

struct pool *pool_new(size_t slots)
{
    (void)slots;
    return NULL;
}

struct allocator pool_allocator(struct pool *p)
{
    (void)p;
    return (struct allocator){ 0 };
}

void pool_free(struct pool *p)
{
    (void)p;
}

struct index {
    int todo;
};

/* An empty index. NULL when an allocator cannot do what its part needs. */
struct index *index_new(struct allocator temporary, struct allocator records,
                        struct allocator spellings)
{
    (void)temporary, (void)records, (void)spellings;
    return NULL;
}

/* Counts every word of a line. False when there was no room for one of them. */
bool index_line(struct index *x, const char *line)
{
    (void)x, (void)line;
    return false;
}

/* 0 when the word is not there. */
size_t index_count(const struct index *x, const char *word)
{
    (void)x, (void)word;
    return 0;
}

/* False when the word is not there. */
bool index_remove(struct index *x, const char *word)
{
    (void)x, (void)word;
    return false;
}

/* Gives every record and every spelling back. */
void index_free(struct index *x)
{
    (void)x;
}

int main(void)
{
    /* Count the words of standard input and print each with its count. */
    return 0;
}
