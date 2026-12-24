The tests are for the last version: both links in a struct of their own, which is the first member of each track. They call these functions and never look inside the structs:

```c
struct playlist;
struct track;

struct playlist *playlist_new(void);
void playlist_free(struct playlist *p);   /* the tracks stay */

/* A track in no playlist, with a copy of this title. */
struct track *track_new(const char *title);
const char *track_title(const struct track *t);
void track_free(struct track *t);         /* it is in no playlist */

void playlist_add(struct playlist *p, struct track *t);  /* at the end */
void playlist_remove(struct playlist *p, struct track *t);
void playlist_to_front(struct playlist *p, struct track *t);

/* Removes the first track with this title and returns it.
   NULL when there is none. */
struct track *playlist_take(struct playlist *p, const char *title);

/* The ends and the neighbors. NULL where there is nothing more. */
struct track *playlist_first(const struct playlist *p);
struct track *playlist_last(const struct playlist *p);
struct track *playlist_next(const struct playlist *p, const struct track *t);
struct track *playlist_previous(const struct playlist *p,
                                const struct track *t);
```

- A track that is removed or moved is in this playlist. A track that is added is in none.
- Removing a track does not free it. It can be added again, here or elsewhere.
- Adding, removing and moving take no memory: the links are inside the track.

They also run your program. It makes the playlist `A B C`, moves C to the front and prints the titles on one line. Then it removes A and prints them again:

```
C A B
C B
```

The forward-only playlist you begin with, and what `offsetof` reports, are for you: the tests do not look at them.
