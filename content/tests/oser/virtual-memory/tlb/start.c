#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

enum access { READ, WRITE };
enum outcome { TRANSLATED, NOT_MAPPED, PROTECTED };
enum source { FROM_TLB, FROM_TABLE, NOWHERE };
struct page_table;

struct tlb {
    int todo;
};

/* An empty cache with four entries in front of these tables, which stay the caller's.
   NULL without memory. */
struct tlb *tlb_new(struct page_table *t)
{
    (void)t;
    return NULL;
}

/* As page_table_translate. *source is where the page was found, also when the access is not allowed. */
enum outcome tlb_translate(struct tlb *c, uint32_t address, enum access access, uint32_t *physical,
                           enum source *source)
{
    (void)c, (void)address, (void)access, (void)physical, (void)source;
    return NOT_MAPPED;
}

/* As page_table_map. From then on only the new mapping is used. */
bool tlb_map(struct tlb *c, uint32_t page, uint32_t frame, bool writable)
{
    (void)c, (void)page, (void)frame, (void)writable;
    return false;
}

void tlb_free(struct tlb *c)
{
    (void)c;
}
