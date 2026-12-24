#include <stdio.h>
#include <stdlib.h>

struct track {
    int todo;
};

struct playlist {
    int todo;
};

struct playlist *playlist_new(void)
{
    return NULL;
}

/* The tracks stay. */
void playlist_free(struct playlist *p)
{
    (void)p;
}

/* A track in no playlist, with a copy of this title. */
struct track *track_new(const char *title)
{
    (void)title;
    return NULL;
}

const char *track_title(const struct track *t)
{
    (void)t;
    return "";
}

void track_free(struct track *t)
{
    (void)t;
}

/* At the end. */
void playlist_add(struct playlist *p, struct track *t)
{
    (void)p, (void)t;
}

/* The track itself stays. */
void playlist_remove(struct playlist *p, struct track *t)
{
    (void)p, (void)t;
}

void playlist_to_front(struct playlist *p, struct track *t)
{
    (void)p, (void)t;
}

/* Removes the first track with this title and returns it. NULL when there is none. */
struct track *playlist_take(struct playlist *p, const char *title)
{
    (void)p, (void)title;
    return NULL;
}

/* The ends and the neighbors. NULL where there is nothing more. */
struct track *playlist_first(const struct playlist *p)
{
    (void)p;
    return NULL;
}

struct track *playlist_last(const struct playlist *p)
{
    (void)p;
    return NULL;
}

struct track *playlist_next(const struct playlist *p, const struct track *t)
{
    (void)p, (void)t;
    return NULL;
}

struct track *playlist_previous(const struct playlist *p, const struct track *t)
{
    (void)p, (void)t;
    return NULL;
}

int main(void)
{
    /* A B C, then C to the front, then without A. */
    return 0;
}
