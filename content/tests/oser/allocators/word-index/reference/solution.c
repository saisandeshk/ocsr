#define _POSIX_C_SOURCE 200809L
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct arena;
struct arena *arena_new(size_t capacity);
void *arena_alloc(struct arena *a, size_t size, size_t alignment);
void arena_reset(struct arena *a);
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
    size_t exact, alignment;
};

static bool is_valid(size_t bytes, size_t alignment, size_t largest)
{
    return bytes != 0 && alignment != 0 && (alignment & (alignment - 1)) == 0 && alignment <= largest;
}

enum { ARENA_ALIGNMENT = 4096, FREELIST_ALIGNMENT = 16 };

static void *from_arena(void *context, size_t bytes, size_t alignment)
{
    return is_valid(bytes, alignment, ARENA_ALIGNMENT) ? arena_alloc(context, bytes, alignment) : NULL;
}

static void *from_freelist(void *context, size_t bytes, size_t alignment)
{
    return is_valid(bytes, alignment, FREELIST_ALIGNMENT) ? freelist_alloc(context, bytes) : NULL;
}

static void to_freelist(void *context, void *block)
{
    freelist_release(context, block);
}

struct allocator arena_allocator(struct arena *a)
{
    static const struct allocator_ops ops = { from_arena, NULL };
    return (struct allocator){ &ops, a, 0, ARENA_ALIGNMENT };
}

struct allocator freelist_allocator(struct freelist *f)
{
    static const struct allocator_ops ops = { from_freelist, to_freelist };
    return (struct allocator){ &ops, f, 0, FREELIST_ALIGNMENT };
}

struct word {
    struct word *next;
    char *spelling;
    size_t count;
};

union slot {
    struct word record;
    union slot *next;
};

struct pool {
    union slot *slots, *unused;
};

struct pool *pool_new(size_t slots)
{
    struct pool *p = malloc(sizeof *p);
    union slot *all = calloc(slots, sizeof *all); /* it checks the product */
    if (p == NULL || all == NULL) {
        free(p);
        free(all);
        return NULL;
    }
    *p = (struct pool){ all, NULL };
    for (size_t i = slots; i > 0; i--) {
        all[i - 1].next = p->unused;
        p->unused = &all[i - 1];
    }
    return p;
}

void pool_free(struct pool *p)
{
    free(p->slots);
    free(p);
}

static void *from_pool(void *context, size_t bytes, size_t alignment)
{
    struct pool *p = context;
    if (bytes != sizeof(struct word) || !is_valid(bytes, alignment, _Alignof(union slot)) || p->unused == NULL) {
        return NULL;
    }
    union slot *s = p->unused;
    p->unused = s->next;
    return s;
}

static void to_pool(void *context, void *block)
{
    struct pool *p = context;
    union slot *s = block;
    s->next = p->unused;
    p->unused = s;
}

struct allocator pool_allocator(struct pool *p)
{
    static const struct allocator_ops ops = { from_pool, to_pool };
    return (struct allocator){ &ops, p, sizeof(struct word), _Alignof(union slot) };
}

struct index {
    struct allocator temporary, records, spellings;
    struct word *words;
};

struct index *index_new(struct allocator temporary, struct allocator records, struct allocator spellings)
{
    bool can = temporary.exact == 0 && spellings.exact == 0 && spellings.ops->release != NULL &&
               (records.exact == 0 || records.exact == sizeof(struct word)) &&
               records.alignment >= _Alignof(struct word) && records.ops->release != NULL;
    struct index *x = can ? malloc(sizeof *x) : NULL;
    if (x != NULL) {
        *x = (struct index){ temporary, records, spellings, NULL };
    }
    return x;
}

/* The link that leads to the word, or the one at the end. */
static struct word **find(struct index *x, const char *word)
{
    struct word **link = &x->words;
    while (*link != NULL && strcmp((*link)->spelling, word) != 0) {
        link = &(*link)->next;
    }
    return link;
}

static bool count_word(struct index *x, const char *word)
{
    struct word **link = find(x, word);
    if (*link != NULL) {
        (*link)->count++;
        return true;
    }
    size_t size = strlen(word) + 1;
    struct word *w = x->records.ops->allocate(x->records.context, sizeof *w, _Alignof(struct word));
    if (w == NULL) {
        return false;
    }
    char *spelling = x->spellings.ops->allocate(x->spellings.context, size, 1);
    if (spelling == NULL) {
        x->records.ops->release(x->records.context, w);
        return false;
    }
    memcpy(spelling, word, size);
    *w = (struct word){ NULL, spelling, 1 };
    *link = w; /* only now is it a part of the index */
    return true;
}

bool index_line(struct index *x, const char *line)
{
    for (;;) {
        line += strspn(line, " ");
        size_t length = strcspn(line, " ");
        if (length == 0) {
            return true;
        }
        char *word = x->temporary.ops->allocate(x->temporary.context, length + 1, 1);
        if (word == NULL) {
            return false;
        }
        memcpy(word, line, length);
        word[length] = '\0';
        if (!count_word(x, word)) {
            return false;
        }
        line += length;
    }
}

size_t index_count(const struct index *x, const char *word)
{
    const struct word *w = x->words;
    while (w != NULL && strcmp(w->spelling, word) != 0) {
        w = w->next;
    }
    return w != NULL ? w->count : 0;
}

static void remove_at(struct index *x, struct word **link)
{
    struct word *w = *link;
    *link = w->next;
    x->spellings.ops->release(x->spellings.context, w->spelling);
    x->records.ops->release(x->records.context, w);
}

bool index_remove(struct index *x, const char *word)
{
    struct word **link = find(x, word);
    if (*link == NULL) {
        return false;
    }
    remove_at(x, link);
    return true;
}

void index_free(struct index *x)
{
    while (x->words != NULL) {
        remove_at(x, &x->words);
    }
    free(x);
}

static bool index_text(struct index *x, struct arena *lines)
{
    char *line = NULL;
    size_t room = 0;
    ssize_t length;
    bool ok = true;
    while (ok && (length = getline(&line, &room, stdin)) > 0) {
        if (line[length - 1] == '\n') {
            line[length - 1] = '\0';
        }
        ok = index_line(x, line);
        arena_reset(lines);
    }
    free(line);
    return ok && !ferror(stdin);
}

int main(void)
{
    struct arena *lines = arena_new(1 << 16);
    struct pool *records = pool_new(1 << 14);
    struct freelist *spellings = freelist_new(1 << 20);
    struct index *x = NULL;
    if (lines != NULL && records != NULL && spellings != NULL) {
        x = index_new(arena_allocator(lines), pool_allocator(records), freelist_allocator(spellings));
    }
    bool ok = x != NULL && index_text(x, lines);
    if (ok) {
        for (const struct word *w = x->words; w != NULL; w = w->next) {
            printf("%s %zu\n", w->spelling, w->count);
        }
    } else {
        fputs("words: no room for this text\n", stderr);
    }
    if (x != NULL) index_free(x);
    if (lines != NULL) arena_free(lines);
    if (records != NULL) pool_free(records);
    if (spellings != NULL) freelist_free(spellings);
    return ok ? 0 : 1;
}
