#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct lru_counts {
    long hits, misses, evictions;
};

struct link {
    struct link *previous, *next;
};

/* One slot. It is in the recency list and in the chain of its bucket, or in the row of free slots. */
struct record {
    struct link recency; /* first, so that a pointer to it is a pointer to the record */
    struct record *next; /* in the bucket, or among the free slots */
    char *key;
    int value;
};

struct lru {
    struct record *slots, *free, **buckets;
    size_t room; /* the number of buckets */
    struct link ends; /* a ring: next is the last used, previous the one to evict */
    struct lru_counts counts;
};

static size_t hash(const char *s)
{
    size_t h = 1469598103934665603u;
    while (*s)
        h = (h ^ (unsigned char)*s++) * 1099511628211u;
    return h;
}

struct lru *lru_new(size_t capacity)
{
    struct lru *c = calloc(1, sizeof *c);
    if (!c)
        return NULL;
    c->room = capacity;
    c->slots = calloc(capacity, sizeof *c->slots);
    c->buckets = calloc(c->room, sizeof *c->buckets);
    if (!c->slots || !c->buckets) {
        free(c->slots);
        free(c->buckets);
        free(c);
        return NULL;
    }
    c->ends.previous = c->ends.next = &c->ends;
    for (size_t i = 0; i < capacity; i++) {
        c->slots[i].next = c->free;
        c->free = &c->slots[i];
    }
    return c;
}

static void detach(struct link *l)
{
    l->previous->next = l->next;
    l->next->previous = l->previous;
}

static void attach_first(struct lru *c, struct link *l)
{
    l->previous = &c->ends;
    l->next = c->ends.next;
    l->next->previous = l;
    c->ends.next = l;
}

static void promote(struct lru *c, struct record *r)
{
    detach(&r->recency);
    attach_first(c, &r->recency);
}

/* The link that points to the record of this key. It points to NULL when there is none. */
static struct record **place(struct lru *c, const char *key)
{
    struct record **at = &c->buckets[hash(key) % c->room];
    while (*at && strcmp((*at)->key, key) != 0)
        at = &(*at)->next;
    return at;
}

/* Takes a record out of both indexes. Only then its slot is free. */
static void discard(struct lru *c, struct record **at)
{
    struct record *r = *at;
    *at = r->next;
    detach(&r->recency);
    free(r->key);
    r->key = NULL;
    r->next = c->free;
    c->free = r;
}

bool lru_put(struct lru *c, const char *key, int value)
{
    struct record *r = *place(c, key);
    if (r) {
        r->value = value;
        promote(c, r);
        return true;
    }
    /* Everything that can fail comes before anything changes. */
    size_t size = strlen(key) + 1;
    char *copy = malloc(size);
    if (!copy)
        return false;
    memcpy(copy, key, size);
    if (!c->free) {
        discard(c, place(c, ((struct record *)c->ends.previous)->key));
        c->counts.evictions++;
    }
    struct record **at = &c->buckets[hash(key) % c->room];
    r = c->free;
    c->free = r->next;
    r->key = copy;
    r->value = value;
    r->next = *at;
    *at = r;
    attach_first(c, &r->recency);
    return true;
}

bool lru_get(struct lru *c, const char *key, int *value)
{
    struct record *r = *place(c, key);
    if (!r) {
        c->counts.misses++;
        return false;
    }
    c->counts.hits++;
    promote(c, r);
    *value = r->value;
    return true;
}

bool lru_delete(struct lru *c, const char *key)
{
    struct record **at = place(c, key);
    if (!*at)
        return false;
    detach(&(*at)->recency);
    (*at)->recency.previous = (*at)->recency.next = &(*at)->recency;
    return true;
}

struct lru_counts lru_counts(const struct lru *c)
{
    return c->counts;
}

void lru_free(struct lru *c)
{
    if (!c)
        return;
    for (struct link *l = c->ends.next; l != &c->ends; l = l->next)
        free(((struct record *)l)->key);
    free(c->slots);
    free(c->buckets);
    free(c);
}

int main(int argc, char **argv)
{
    long capacity = argc == 2 ? strtol(argv[1], NULL, 10) : 0;
    struct lru *c = capacity > 0 ? lru_new((size_t)capacity) : NULL;
    char command[8], key[256];
    int value;
    if (!c) {
        fputs("usage: lru <capacity, at least 1>\n", stderr);
        return 1;
    }
    while (scanf("%7s %255s", command, key) == 2)
        if (strcmp(command, "put") == 0 && scanf("%d", &value) == 1) {
            if (!lru_put(c, key, value))
                fputs("lru: out of memory\n", stderr);
        } else if (strcmp(command, "delete") == 0) {
            lru_delete(c, key);
        } else if (strcmp(command, "get") == 0) {
            if (lru_get(c, key, &value))
                printf("%d\n", value);
            else
                puts("miss");
        }
    struct lru_counts n = lru_counts(c);
    printf("hits %ld\nmisses %ld\nevictions %ld\n", n.hits, n.misses, n.evictions);
    lru_free(c);
    return 0;
}
