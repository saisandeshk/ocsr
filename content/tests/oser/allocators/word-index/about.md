An allocator now says what it can do. The operations are those of [the interface](05e.md):

```c
struct allocator {
    const struct allocator_ops *ops;
    void *context;
    size_t exact;     /* the only size it hands out, or 0 for any */
    size_t alignment; /* the largest it supports */
};

struct allocator arena_allocator(struct arena *a);
struct allocator freelist_allocator(struct freelist *f);

/* Slots for the records of the index, and what hands them out. */
struct pool;
struct pool *pool_new(size_t slots);
struct allocator pool_allocator(struct pool *p);
void pool_free(struct pool *p);
```

The tests give your index these allocators and some of their own:

```c
/* An empty index. NULL when an allocator cannot do what its part needs. */
struct index;
struct index *index_new(struct allocator temporary,
                        struct allocator records,
                        struct allocator spellings);

/* Counts every word of a line. Words have blanks between them.
   False when there was no room for one of them: that word is not counted,
   and those from earlier lines are as they were. */
bool index_line(struct index *x, const char *line);

/* 0 when the word is not there. */
size_t index_count(const struct index *x, const char *word);

/* False when the word is not there. */
bool index_remove(struct index *x, const char *word);

/* Gives every record and every spelling back. */
void index_free(struct index *x);
```

- The words of a line are copied to `temporary` first. Whoever owns that arena resets it after each line, and uses it for the next.
- A word has one record and one spelling, however often it comes: a known word asks neither of the two for room. Both are given back when the word is removed.
- `records` and `spellings` have to release single blocks. `temporary` need not.
- What the index needs for itself, such as a table, can come from `malloc`.

`arena.c` and `first-fit.c` in the same folder become part of the program by themselves. The pool for these records and the adapters stand in this file.

They also run your program. It reads a text from its standard input and prints each word with its count, in any order:

```console
$ printf 'red red\nblue red\n' | ./words
red 3
blue 1
```
