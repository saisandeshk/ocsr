#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

enum access { READ, WRITE };
enum outcome { TRANSLATED, NOT_MAPPED, PROTECTED };
enum source { FROM_TLB, FROM_TABLE, NOWHERE };

struct page_table;
bool page_table_map(struct page_table *t, uint32_t page, uint32_t frame, bool writable);
uint32_t page_table_entry(const struct page_table *t, uint32_t page);

enum { ENTRIES = 4 };

struct tlb {
    struct page_table *tables;
    struct {
        uint32_t page;
        uint32_t word; /* the entry of the tables with its flags. 0 when this place is free */
    } entries[ENTRIES];
    size_t next; /* the place that is filled next: the one filled longest ago */
};

struct tlb *tlb_new(struct page_table *t)
{
    struct tlb *c = calloc(1, sizeof *c);
    if (c != NULL) {
        c->tables = t;
    }
    return c;
}

static size_t place_of(const struct tlb *c, uint32_t page)
{
    size_t i = 0;
    while (i < ENTRIES && !(c->entries[i].word != 0 && c->entries[i].page == page)) {
        i++;
    }
    return i;
}

enum outcome tlb_translate(struct tlb *c, uint32_t address, enum access access, uint32_t *physical,
                           enum source *source)
{
    uint32_t page = address >> 12;
    size_t i = place_of(c, page);
    *source = FROM_TLB;
    if (i < ENTRIES) {
        *physical = (c->entries[i].word & ~0xFFFu) | (address & 0xFFF);
        return TRANSLATED;
    }
    if (i == ENTRIES) {
        uint32_t word = page_table_entry(c->tables, page);
        if (word == 0) {
            *source = NOWHERE;
            return NOT_MAPPED;
        }
        *source = FROM_TABLE;
        i = c->next;
        c->next = (c->next + 1) % ENTRIES;
        c->entries[i].page = page;
        c->entries[i].word = word;
    }
    uint32_t word = c->entries[i].word;
    if (access == WRITE && !(word & 2)) {
        return PROTECTED;
    }
    *physical = (word & ~0xFFFu) | (address & 0xFFF);
    return TRANSLATED;
}

bool tlb_map(struct tlb *c, uint32_t page, uint32_t frame, bool writable)
{
    if (!page_table_map(c->tables, page, frame, writable)) {
        return false;
    }
    size_t i = place_of(c, page);
    if (i < ENTRIES) {
        c->entries[i].word = 0;
    }
    return true;
}

void tlb_free(struct tlb *c)
{
    free(c);
}
