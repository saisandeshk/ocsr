#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { PAGE = 4096, TLB_ENTRIES = 4, MAX_RANGES = 64, MAX_PAGES = 1024 };

struct range {
    unsigned long start, end;
    bool writable;
};

/* What the page table says about a page, and where its bytes are while it has no frame. */
struct page {
    bool present;
    size_t frame;
    unsigned char *saved; /* NULL while it is still all zeros */
};

struct frame {
    size_t page;
    bool dirty; /* its bytes differ from the saved ones */
    bool marked;
    unsigned char bytes[PAGE];
};

struct machine {
    bool clock; /* or first in, first out */
    struct range ranges[MAX_RANGES];
    size_t range_count;
    struct page pages[MAX_PAGES];
    struct frame *frames;
    size_t frame_count, used, hand;
    size_t tlb[TLB_ENTRIES], tlb_used; /* page numbers, the oldest first. The frame is looked up in the table */
    size_t tlb_misses, faults, evictions;
};

static void fail(const char *why)
{
    fprintf(stderr, "vmsim: %s\n", why);
    exit(1);
}

static const struct range *range_of(const struct machine *m, unsigned long address)
{
    for (size_t i = 0; i < m->range_count; i++) {
        if (address >= m->ranges[i].start && address < m->ranges[i].end) {
            return &m->ranges[i];
        }
    }
    return NULL;
}

static size_t in_tlb(const struct machine *m, size_t page)
{
    size_t i = 0;
    while (i < m->tlb_used && m->tlb[i] != page) {
        i++;
    }
    return i;
}

static void drop_from_tlb(struct machine *m, size_t i)
{
    m->tlb_used--;
    memmove(&m->tlb[i], &m->tlb[i + 1], (m->tlb_used - i) * sizeof *m->tlb);
}

/* Frees a frame. The two policies differ only in whether a mark protects a page. */
static size_t evict(struct machine *m)
{
    while (m->clock && m->frames[m->hand].marked) {
        m->frames[m->hand].marked = false;
        m->hand = (m->hand + 1) % m->frame_count;
    }
    size_t frame = m->hand;
    m->hand = (frame + 1) % m->frame_count;
    struct frame *f = &m->frames[frame];
    struct page *old = &m->pages[f->page];
    if (f->dirty) {
        if (old->saved == NULL && (old->saved = malloc(PAGE)) == NULL) {
            fail("no memory");
        }
        memcpy(old->saved, f->bytes, PAGE);
    }
    old->present = false;
    size_t entry = in_tlb(m, f->page);
    if (entry < m->tlb_used) {
        drop_from_tlb(m, entry);
    }
    printf("page %zu leaves\n", f->page);
    m->evictions++;
    return frame;
}

static void load(struct machine *m, size_t page)
{
    size_t frame = m->used < m->frame_count ? m->used++ : evict(m);
    struct frame *f = &m->frames[frame];
    f->page = page;
    f->dirty = false;
    if (m->pages[page].saved != NULL) {
        memcpy(f->bytes, m->pages[page].saved, PAGE);
    } else {
        memset(f->bytes, 0, PAGE);
    }
    m->pages[page].present = true;
    m->pages[page].frame = frame;
    m->faults++;
}

/* The frame of a page that may be accessed. */
static struct frame *translate(struct machine *m, size_t page)
{
    if (in_tlb(m, page) == m->tlb_used) {
        m->tlb_misses++;
        if (!m->pages[page].present) {
            load(m, page);
        }
        if (m->tlb_used == TLB_ENTRIES) {
            drop_from_tlb(m, 0);
        }
        m->tlb[m->tlb_used++] = page;
    }
    struct frame *f = &m->frames[m->pages[page].frame];
    f->marked = true;
    return f;
}

static void access(struct machine *m, const char *address_text, const char *value)
{
    unsigned long address = strtoul(address_text, NULL, 0);
    const struct range *r = range_of(m, address);
    if (r == NULL) {
        printf("%s is not mapped\n", address_text);
    } else {
        struct frame *f = translate(m, address / PAGE);
        if (value != NULL && !r->writable) {
            printf("%s is read-only\n", address_text);
            return;
        }
        unsigned char *byte = &f->bytes[address % PAGE];
        if (value != NULL) {
            *byte = (unsigned char)strtoul(value, NULL, 0);
            f->dirty = true;
        } else {
            printf("%s = %d\n", address_text, *byte);
        }
    }
}

static void map(struct machine *m, const char *start, const char *end, const char *rights)
{
    struct range r = { strtoul(start, NULL, 0), strtoul(end, NULL, 0), strcmp(rights, "rw") == 0 };
    if (m->range_count == MAX_RANGES || r.end > (unsigned long)MAX_PAGES * PAGE) {
        fail("this range is too much");
    }
    m->ranges[m->range_count++] = r;
}

int main(int argc, char **argv)
{
    static struct machine m;
    m.clock = argc == 3 && strcmp(argv[1], "clock") == 0;
    m.frame_count = argc == 3 ? strtoul(argv[2], NULL, 10) : 0;
    if (m.frame_count == 0 || m.frame_count > MAX_PAGES || (!m.clock && strcmp(argv[1], "fifo") != 0)) {
        fputs("usage: vmsim fifo|clock <frames>\n", stderr);
        return 2;
    }
    m.frames = calloc(m.frame_count, sizeof *m.frames);
    if (m.frames == NULL) {
        fail("no memory");
    }
    char line[200], word[4][50];
    while (fgets(line, sizeof line, stdin) != NULL) {
        int n = sscanf(line, "%49s %49s %49s %49s", word[0], word[1], word[2], word[3]);
        if (n == 4 && strcmp(word[0], "map") == 0) {
            map(&m, word[1], word[2], word[3]);
        } else if (n == 2 && strcmp(word[0], "read") == 0) {
            access(&m, word[1], NULL);
        } else if (n == 3 && strcmp(word[0], "write") == 0) {
            access(&m, word[1], word[2]);
        } else if (n > 0) {
            fail("a command that is not known");
        }
    }
    printf("tlb misses %zu\npage faults %zu\nevictions %zu\n", m.tlb_misses, m.faults, m.evictions);
    for (size_t i = 0; i < MAX_PAGES; i++) {
        free(m.pages[i].saved);
    }
    free(m.frames);
    return 0;
}
