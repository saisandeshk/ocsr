#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

enum access { READ, WRITE };
enum outcome { TRANSLATED, NOT_MAPPED, PROTECTED };

/* An address: 10 bits for the first table, 10 for the second, 12 for the byte.
   An entry: 20 bits of frame, 10 that are clear, and two flags. */
#define OFFSET_BITS 12
#define INDEX_BITS 10
#define ENTRIES (1u << INDEX_BITS)
#define OFFSET_MASK ((1u << OFFSET_BITS) - 1)
#define FRAME_MASK (~OFFSET_MASK)
#define PRESENT 1u
#define WRITABLE 2u
#define NUMBERS (1u << 2 * INDEX_BITS) /* of pages, and of frames */

_Static_assert(OFFSET_BITS + 2 * INDEX_BITS == 32, "an address is fully used");
_Static_assert((FRAME_MASK & (PRESENT | WRITABLE)) == 0, "the flags are outside the frame number");

struct page_table {
    uint32_t *leaves[ENTRIES];
};

struct page_table *page_table_new(void)
{
    return calloc(1, sizeof(struct page_table));
}

bool page_table_map(struct page_table *t, uint32_t page, uint32_t frame, bool writable)
{
    if (page >= NUMBERS || frame >= NUMBERS) {
        return false;
    }
    uint32_t **leaf = &t->leaves[page >> INDEX_BITS];
    if (*leaf == NULL) {
        *leaf = calloc(ENTRIES, sizeof **leaf);
        if (*leaf == NULL) {
            return false;
        }
    }
    (*leaf)[page % ENTRIES] = frame << OFFSET_BITS | (writable ? WRITABLE : 0) | PRESENT;
    return true;
}

uint32_t page_table_entry(const struct page_table *t, uint32_t page)
{
    const uint32_t *leaf = page < NUMBERS ? t->leaves[page >> INDEX_BITS] : NULL;
    return leaf != NULL ? leaf[page % ENTRIES] : 0;
}

enum outcome page_table_translate(const struct page_table *t, uint32_t address, enum access access,
                                  uint32_t *physical)
{
    uint32_t entry = page_table_entry(t, address >> OFFSET_BITS);
    if ((entry & FRAME_MASK) == 0) {
        return NOT_MAPPED;
    }
    if (access == WRITE && !(entry & WRITABLE)) {
        return PROTECTED;
    }
    *physical = (entry & FRAME_MASK) | (address & OFFSET_MASK);
    return TRANSLATED;
}

size_t page_table_leaves(const struct page_table *t)
{
    size_t n = 0;
    for (size_t i = 0; i < ENTRIES; i++) {
        n += t->leaves[i] != NULL;
    }
    return n;
}

void page_table_free(struct page_table *t)
{
    for (size_t i = 0; i < ENTRIES; i++) {
        free(t->leaves[i]);
    }
    free(t);
}
