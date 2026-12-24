#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* The list is a ring through this link. It knows nothing of tracks. */
struct link {
    struct link *previous, *next;
};

struct track {
    struct link link; /* first, so that a pointer to it is a pointer to the track */
    char *title;
};

struct playlist {
    struct link ends; /* next is the first track, previous the last, itself when there is none */
};

static void insert_after(struct link *at, struct link *new)
{
    new->previous = at;
    new->next = at->next;
    at->next->previous = new;
    at->next = new;
}

static void unlink_from_list(struct link *l)
{
    l->previous->next = l->next;
    l->next->previous = l->previous;
    l->previous = l->next = NULL;
}

static struct track *track_or_null(const struct playlist *p, struct link *l)
{
    return l == &p->ends ? NULL : (struct track *)l;
}

struct playlist *playlist_new(void)
{
    struct playlist *p = malloc(sizeof *p);
    if (p)
        p->ends.previous = p->ends.next = &p->ends;
    return p;
}

void playlist_free(struct playlist *p)
{
    free(p);
}

struct track *track_new(const char *title)
{
    struct track *t = malloc(sizeof *t);
    size_t size = strlen(title) + 1;
    if (!t)
        return NULL;
    t->link.previous = t->link.next = NULL;
    t->title = malloc(size);
    if (!t->title) {
        free(t);
        return NULL;
    }
    memcpy(t->title, title, size);
    return t;
}

const char *track_title(const struct track *t)
{
    return t->title;
}

void track_free(struct track *t)
{
    if (!t)
        return;
    free(t->title);
    free(t);
}

void playlist_add(struct playlist *p, struct track *t)
{
    insert_after(p->ends.previous, &t->link);
}

void playlist_remove(struct playlist *p, struct track *t)
{
    (void)p;
    unlink_from_list(&t->link);
}

void playlist_to_front(struct playlist *p, struct track *t)
{
    struct track *first = (struct track *)p->ends.next;
    char *title = first->title;
    first->title = t->title;
    t->title = title;
}

struct track *playlist_first(const struct playlist *p)
{
    return track_or_null(p, p->ends.next);
}

struct track *playlist_last(const struct playlist *p)
{
    return track_or_null(p, p->ends.previous);
}

struct track *playlist_next(const struct playlist *p, const struct track *t)
{
    return track_or_null(p, t->link.next);
}

struct track *playlist_previous(const struct playlist *p, const struct track *t)
{
    return track_or_null(p, t->link.previous);
}

struct track *playlist_take(struct playlist *p, const char *title)
{
    for (struct track *t = playlist_first(p); t; t = playlist_next(p, t))
        if (strcmp(t->title, title) == 0) {
            playlist_remove(p, t);
            return t;
        }
    return NULL;
}

static void print(const struct playlist *p)
{
    for (struct track *t = playlist_first(p); t; t = playlist_next(p, t))
        printf("%s%s", t->title, playlist_next(p, t) ? " " : "\n");
}

int main(void)
{
    struct playlist *p = playlist_new();
    struct track *a = track_new("A"), *b = track_new("B"), *c = track_new("C");
    if (!p || !a || !b || !c)
        return 1;
    playlist_add(p, a);
    playlist_add(p, b);
    playlist_add(p, c);
    playlist_to_front(p, c);
    print(p);
    playlist_remove(p, a);
    print(p);
    playlist_free(p);
    track_free(a);
    track_free(b);
    track_free(c);
    return 0;
}
