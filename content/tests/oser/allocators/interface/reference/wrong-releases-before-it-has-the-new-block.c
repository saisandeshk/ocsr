#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

struct arena;
struct arena *arena_new(size_t capacity);
void *arena_alloc(struct arena *a, size_t size, size_t alignment);
void arena_free(struct arena *a);

struct freelist;
struct freelist *freelist_new(size_t bytes);
void *freelist_alloc(struct freelist *f, size_t size);
void freelist_release(struct freelist *f, void *block);
void freelist_free(struct freelist *f);

struct allocator_ops {
    void *(*allocate)(void *context, size_t bytes, size_t alignment);
    void (*release)(void *context, void *block);
};

struct allocator {
    const struct allocator_ops *ops;
    void *context;
};

static bool is_valid(size_t bytes, size_t alignment)
{
    return bytes != 0 && alignment != 0 && (alignment & (alignment - 1)) == 0;
}

static void *from_arena(void *context, size_t bytes, size_t alignment)
{
    return is_valid(bytes, alignment) ? arena_alloc(context, bytes, alignment) : NULL;
}

static void *from_freelist(void *context, size_t bytes, size_t alignment)
{
    /* Its blocks are aligned to 16 and no further. */
    return is_valid(bytes, alignment) && alignment <= 16 ? freelist_alloc(context, bytes) : NULL;
}

static void to_freelist(void *context, void *block)
{
    freelist_release(context, block);
}

static const struct allocator_ops arena_ops = { from_arena, NULL };
static const struct allocator_ops freelist_ops = { from_freelist, to_freelist };

struct allocator arena_allocator(struct arena *a)
{
    return (struct allocator){ &arena_ops, a };
}

struct allocator freelist_allocator(struct freelist *f)
{
    return (struct allocator){ &freelist_ops, f };
}

struct array {
    unsigned char *bytes;
    size_t length, capacity;
    struct allocator from;
};

static void *request(struct array *a, size_t bytes)
{
    return a->from.ops->allocate(a->from.context, bytes, _Alignof(void *));
}

static void give_back(struct array *a, void *block)
{
    if (a->from.ops->release != NULL) {
        a->from.ops->release(a->from.context, block);
    }
}

bool array_init(struct array *a, struct allocator from)
{
    *a = (struct array){ .from = from };
    a->bytes = request(a, 4);
    if (a->bytes == NULL) {
        return false;
    }
    a->capacity = 4;
    return true;
}

bool array_push(struct array *a, unsigned char byte)
{
    if (a->length == a->capacity) {
        if (a->capacity > SIZE_MAX / 2) {
            return false;
        }
        give_back(a, a->bytes);
        unsigned char *more = request(a, a->capacity * 2);
        if (more == NULL) {
            return false;
        }
        memcpy(more, a->bytes, a->length);
        a->bytes = more;
        a->capacity *= 2;
    }
    a->bytes[a->length++] = byte;
    return true;
}

void array_free(struct array *a)
{
    give_back(a, a->bytes);
    *a = (struct array){ .from = a->from };
}

/* Stands before another allocator and refuses its second request. */
struct failing {
    struct allocator behind;
    int requests;
};

static void *all_but_the_second(void *context, size_t bytes, size_t alignment)
{
    struct failing *f = context;
    return ++f->requests == 2 ? NULL : f->behind.ops->allocate(f->behind.context, bytes, alignment);
}

static void pass_on(void *context, void *block)
{
    struct failing *f = context;
    if (f->behind.ops->release != NULL) {
        f->behind.ops->release(f->behind.context, block);
    }
}

static const struct allocator_ops failing_ops = { all_but_the_second, pass_on };

static int show(struct allocator from, const char *text)
{
    struct array a;
    if (!array_init(&a, from)) {
        fputs("no memory\n", stderr);
        return 1;
    }
    bool grown = true;
    while (grown && *text != '\0') {
        grown = array_push(&a, (unsigned char)*text++);
    }
    printf("%slength=%zu capacity=%zu data=%.*s\n", grown ? "" : "growth failed ", a.length, a.capacity, (int)a.length,
           (const char *)a.bytes);
    array_free(&a);
    return 0;
}

int main(int argc, char **argv)
{
    bool fail = argc == 4 && strcmp(argv[3], "--fail-second") == 0;
    bool arena = argc > 1 && strcmp(argv[1], "arena") == 0;
    if (!(argc == 3 || fail) || !(arena || strcmp(argv[1], "freelist") == 0)) {
        fputs("usage: grow arena|freelist <text> [--fail-second]\n", stderr);
        return 2;
    }
    /* All blocks of an array are together less than four times its text, and each may have a header. */
    size_t room = 4 * strlen(argv[2]) + 4096;
    struct arena *a = arena ? arena_new(room) : NULL;
    struct freelist *f = arena ? NULL : freelist_new(room);
    if (a == NULL && f == NULL) {
        fputs("no memory\n", stderr);
        return 1;
    }
    struct allocator from = arena ? arena_allocator(a) : freelist_allocator(f);
    struct failing failing = { from, 0 };
    int status = show(fail ? (struct allocator){ &failing_ops, &failing } : from, argv[2]);
    if (arena) {
        arena_free(a);
    } else {
        freelist_free(f);
    }
    return status;
}
