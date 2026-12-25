The cache stands in front of [your page tables](06b.md). `page-tables.c` in the same folder becomes part of the program by itself. The tests call these functions:

```c
enum source { FROM_TLB, FROM_TABLE, NOWHERE };
struct tlb;

/* An empty cache with four entries in front of these tables, which stay
   the caller's. NULL without memory. */
struct tlb *tlb_new(struct page_table *t);

/* As page_table_translate. *source is where the page was found, also when
   the access is not allowed. */
enum outcome tlb_translate(struct tlb *c, uint32_t address,
                           enum access access, uint32_t *physical,
                           enum source *source);

/* As page_table_map. From then on only the new mapping is used. */
bool tlb_map(struct tlb *c, uint32_t page, uint32_t frame, bool writable);

void tlb_free(struct tlb *c);
```

- A page that was found in the tables is in the cache afterwards.
- With four pages in the cache, all four are found there. Which one leaves for a fifth is up to you.

Later steps can use this file too, so try it from another one.
