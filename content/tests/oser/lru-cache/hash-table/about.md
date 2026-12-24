The tests call these functions. What is inside a `struct counts` is up to you: they only hold a pointer to one.

```c
struct counts;

/* Empty, with this many buckets. */
struct counts *counts_new(size_t buckets);

/* One more of this word. */
void counts_add(struct counts *t, const char *word);

/* How often a word was added, 0 if never. */
int counts_get(const struct counts *t, const char *word);

/* Calls visit once for every word, with the caller's context. */
void counts_each(const struct counts *t,
                 void (*visit)(const char *word, int count, void *context),
                 void *context);

void counts_free(struct counts *t);
```

- `counts_add` is given a buffer that the caller reuses for the next word, so the table keeps a copy of its own.
- With a single bucket every word collides, and each must still be counted by itself.
- `counts_free` releases everything the table has taken.

They also run your program. It reads words from its standard input, separated by blanks and line breaks, and prints every distinct word with its count, one to a line, in any order. After them comes how many there were:

```
pear 2
plum 1
2 distinct
```

Measuring the comparisons and explaining the three cases is for you: the tests do not look at it.
