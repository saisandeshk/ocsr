#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

enum access { READ, WRITE };
enum outcome { TRANSLATED, NOT_MAPPED, PROTECTED };

struct page_table {
    int todo;
};

/* No page is mapped yet. NULL without memory. */
struct page_table *page_table_new(void)
{
    return NULL;
}

/* Maps a page to a frame, also when it was mapped before. False when either number has more
   than 20 bits, or without memory: then nothing has changed. */
bool page_table_map(struct page_table *t, uint32_t page, uint32_t frame, bool writable)
{
    (void)t, (void)page, (void)frame, (void)writable;
    return false;
}

/* The entry of the second table as one word. 0 when there is none. */
uint32_t page_table_entry(const struct page_table *t, uint32_t page)
{
    (void)t, (void)page;
    return 0;
}

/* *physical is only set when the outcome is TRANSLATED. */
enum outcome page_table_translate(const struct page_table *t, uint32_t address, enum access access,
                                  uint32_t *physical)
{
    (void)t, (void)address, (void)access, (void)physical;
    return NOT_MAPPED;
}

/* How many second-level tables there are now. */
size_t page_table_leaves(const struct page_table *t)
{
    (void)t;
    return 0;
}

void page_table_free(struct page_table *t)
{
    (void)t;
}
