#include <stdbool.h>
#include <stddef.h>

struct arena;
struct freelist;

struct allocator_ops {
    /* Only when alignment is a power of two that it supports, and bytes is not 0.
       NULL when it cannot: then nothing has changed. */
    void *(*allocate)(void *context, size_t bytes, size_t alignment);
    /* NULL when only the owner can release, everything at once. */
    void (*release)(void *context, void *block);
};

struct allocator {
    const struct allocator_ops *ops;
    void *context;
};

struct array {
    unsigned char *bytes;
    size_t length, capacity;
    struct allocator from;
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

/* An empty array with room for four bytes. False when there is none. */
bool array_init(struct array *a, struct allocator from)
{
    *a = (struct array){ .from = from };
    return false;
}

/* False when it has to grow and cannot: then the array is as it was. */
bool array_push(struct array *a, unsigned char byte)
{
    (void)a, (void)byte;
    return false;
}

/* Gives back what the allocator takes back. */
void array_free(struct array *a)
{
    (void)a;
}

int main(int argc, char **argv)
{
    /* ./grow arena|freelist <text> [--fail-second] */
    (void)argc, (void)argv;
    return 0;
}
