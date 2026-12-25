The tests call these functions. What is inside a `struct page_table` is up to you: they only hold a pointer to one.

```c
enum access { READ, WRITE };
enum outcome { TRANSLATED, NOT_MAPPED, PROTECTED };
struct page_table;

/* No page is mapped yet. NULL without memory. */
struct page_table *page_table_new(void);

/* Maps a page to a frame, also when it was mapped before. False when
   either number has more than 20 bits, or without memory: then nothing
   has changed. */
bool page_table_map(struct page_table *t, uint32_t page, uint32_t frame,
                    bool writable);

/* The entry of the second table as one word. 0 when there is none. */
uint32_t page_table_entry(const struct page_table *t, uint32_t page);

/* *physical is only set when the outcome is TRANSLATED. */
enum outcome page_table_translate(const struct page_table *t,
                                  uint32_t address, enum access access,
                                  uint32_t *physical);

/* How many second-level tables there are now. */
size_t page_table_leaves(const struct page_table *t);

void page_table_free(struct page_table *t);
```

Frame 0 is a frame like any other.

Printing the indexes and the offset is for you. Later steps use this file, and a `main` in it would be in their way: try it from another file.
