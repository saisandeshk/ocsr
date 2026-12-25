#include "check.h"
#include "heap.h"

struct slab_cache;
struct slab_counts { size_t empty, partial, full; };
struct slab_cache *cache_new(size_t size, size_t align, size_t slab_size);
size_t cache_per_slab(const struct slab_cache *c);
void *cache_alloc(struct slab_cache *c);
void cache_free(struct slab_cache *c, void *object);
struct slab_counts cache_count(const struct slab_cache *c);
size_t cache_shrink(struct slab_cache *c);
void cache_delete(struct slab_cache *c);

enum { SLAB = 4096, BIG = 900 }; /* four objects of 900 bytes fit into a slab, whatever else is in it */
static struct slab_cache *cache(size_t size, size_t align) { struct slab_cache *c = cache_new(size, align, SLAB); CHECK(c != NULL); return c; }
/* A new object, filled with a letter. */
static char *object(struct slab_cache *c, size_t size, char letter) { char *p = cache_alloc(c); CHECK(p != NULL); memset(p, letter, size); return p; }
/* Whether every byte of an object is still that letter. */
static bool intact(const char *p, size_t size, char letter) { for (size_t i = 0; i < size; i++) if (p[i] != letter) return false; return true; }
/* The slabs as "1 empty, 0 partial, 2 full". */
static const char *slabs(const struct slab_cache *c) { static char s[100]; struct slab_counts n = cache_count(c); snprintf(s, sizeof s, "%zu empty, %zu partial, %zu full", n.empty, n.partial, n.full); return s; }

TEST(four_objects_fill_a_slab_and_the_fifth_needs_another)
{
    struct slab_cache *c = cache(BIG, 4); char *p[5];
    CHECK_EQ(cache_per_slab(c), 4);
    CHECK_STR(slabs(c), "0 empty, 0 partial, 0 full");
    for (int i = 0; i < 4; i++) { CHECK_STR(slabs(c), i ? "0 empty, 1 partial, 0 full" : "0 empty, 0 partial, 0 full"); p[i] = object(c, BIG, 'a'); }
    CHECK_STR(slabs(c), "0 empty, 0 partial, 1 full");
    p[4] = object(c, BIG, 'e');
    CHECK_STR(slabs(c), "0 empty, 1 partial, 1 full");
    cache_free(c, p[4]);
    CHECK_STR(slabs(c), "1 empty, 0 partial, 1 full");
    cache_delete(c);
}
TEST(objects_do_not_share_a_byte)
{
    struct slab_cache *c = cache(BIG, 4); char *p[12];
    for (int i = 0; i < 12; i++) p[i] = object(c, BIG, (char)('a' + i));
    for (int i = 0; i < 12; i++) CHECK(intact(p[i], BIG, (char)('a' + i)));
    cache_delete(c);
}
TEST(every_object_has_the_alignment_it_asked_for)
{
    struct { size_t size, align; } kinds[] = { { 1, 1 }, { 6, 2 }, { 12, 4 }, { 24, 8 }, { 48, 16 }, { 96, 32 }, { 64, 64 }, { 256, 128 } };
    for (size_t k = 0; k < sizeof kinds / sizeof *kinds; k++) {
        struct slab_cache *c = cache(kinds[k].size, kinds[k].align);
        for (int i = 0; i < 200; i++) CHECK_EQ((uintptr_t)object(c, kinds[k].size, 'x') % kinds[k].align, 0);
        cache_delete(c);
    }
}
TEST(a_slab_holds_about_as_many_as_fit)
{
    size_t sizes[] = { 1, 8, 24, 100, 512, 3000 };
    for (size_t k = 0; k < sizeof sizes / sizeof *sizes; k++) {
        struct slab_cache *c = cache(sizes[k], 1); size_t slot = sizes[k] < 8 ? 8 : (sizes[k] + 7) / 8 * 8, per = cache_per_slab(c);
        CHECK(per <= SLAB / sizes[k]);
        CHECK(per >= (SLAB - 256) / slot);
        for (size_t i = 0; i < per; i++) object(c, sizes[k], 'x');
        CHECK_STR(slabs(c), "0 empty, 0 partial, 1 full");
        cache_delete(c);
    }
}
TEST(a_freed_slot_is_used_before_a_new_slab_is_taken)
{
    struct slab_cache *c = cache(BIG, 4); char *p[8];
    for (int i = 0; i < 8; i++) p[i] = object(c, BIG, (char)('a' + i));
    CHECK_STR(slabs(c), "0 empty, 0 partial, 2 full");
    cache_free(c, p[2]);
    CHECK_STR(slabs(c), "0 empty, 1 partial, 1 full");
    CHECK_EQ(object(c, BIG, 'z'), p[2]); /* the only free slot */
    CHECK_STR(slabs(c), "0 empty, 0 partial, 2 full");
    for (int i = 0; i < 8; i++) CHECK(intact(p[i], BIG, i == 2 ? 'z' : (char)('a' + i)));
    cache_delete(c);
}
/* A free slot of one byte has no room for a pointer to the next one. */
TEST(freeing_a_tiny_object_leaves_its_neighbors_alone)
{
    struct slab_cache *c = cache(1, 1); char *p[64];
    for (int i = 0; i < 64; i++) p[i] = object(c, 1, (char)(' ' + i));
    for (int i = 0; i < 64; i += 2) cache_free(c, p[i]);
    for (int i = 1; i < 64; i += 2) CHECK_EQ(*p[i], (char)(' ' + i));
    for (int i = 0; i < 64; i += 2) p[i] = object(c, 1, (char)(' ' + i));
    for (int i = 0; i < 64; i++) CHECK_EQ(*p[i], (char)(' ' + i));
    cache_delete(c);
}
TEST(shrink_gives_back_only_what_is_empty)
{
    struct slab_cache *c = cache(BIG, 4); char *p[12];
    for (int i = 0; i < 12; i++) p[i] = object(c, BIG, (char)('a' + i));
    CHECK_EQ(cache_shrink(c), 0);
    long before = heap.bytes;
    for (int i = 4; i < 8; i++) cache_free(c, p[i]); /* the second slab */
    cache_free(c, p[9]);
    CHECK_STR(slabs(c), "1 empty, 1 partial, 1 full");
    CHECK_EQ(cache_shrink(c), 1);
    CHECK_STR(slabs(c), "0 empty, 1 partial, 1 full");
    long given = before - heap.bytes;
    CHECK(given >= SLAB);
    for (int i = 0; i < 12; i++) if (i < 4 || (i > 7 && i != 9)) CHECK(intact(p[i], BIG, (char)('a' + i)));
    object(c, BIG, 'x'); object(c, BIG, 'y');
    CHECK_STR(slabs(c), "0 empty, 1 partial, 2 full");
    cache_delete(c);
}
TEST(an_empty_slab_is_kept_and_used_again)
{
    struct slab_cache *c = cache(BIG, 4); char *p[4];
    for (int i = 0; i < 4; i++) p[i] = object(c, BIG, 'a');
    for (int i = 0; i < 4; i++) cache_free(c, p[i]);
    CHECK_STR(slabs(c), "1 empty, 0 partial, 0 full");
    long taken = heap.taken;
    for (int i = 0; i < 4; i++) object(c, BIG, 'b');
    CHECK_EQ(heap.taken, taken);
    CHECK_STR(slabs(c), "0 empty, 0 partial, 1 full");
    cache_delete(c);
}
TEST(an_object_that_does_not_fit_gets_no_cache)
{
    CHECK(cache_new(SLAB + 1, 8, SLAB) == NULL);
    CHECK(cache_new(SIZE_MAX, 8, SLAB) == NULL);
}
/* Three thousand steps, the same every time, with a letter in every live object. */
TEST(objects_come_and_go_without_harm)
{
    enum { SIZE = 40, MOST = 300 }; struct slab_cache *c = cache(SIZE, 8); struct { char *p, letter; } live[MOST]; int n = 0; unsigned dice = 3; size_t per = cache_per_slab(c);
    for (int step = 0; step < 3000; step++) {
        dice = dice * 1103515245u + 12345u; unsigned r = dice >> 16;
        if (n == 0 || (n < MOST && r % 9 < 5)) { live[n].letter = (char)('!' + step % 90); live[n].p = object(c, SIZE, live[n].letter); n++; }
        else { int i = (int)(r / 9) % n; CHECK(intact(live[i].p, SIZE, live[i].letter)); cache_free(c, live[i].p); live[i] = live[--n]; }
        struct slab_counts s = cache_count(c); size_t room = s.partial * per + s.full * per;
        CHECK(s.full * per + s.partial <= (size_t)n); CHECK((size_t)n <= room);
    }
    for (int i = 0; i < n; i++) CHECK(intact(live[i].p, SIZE, live[i].letter));
    cache_delete(c);
}
TEST(without_memory_there_is_no_object_and_no_harm)
{
    struct slab_cache *c = cache(BIG, 4); char *p[4];
    for (int i = 0; i < 4; i++) p[i] = object(c, BIG, 'a');
    heap.grants = 0; void *none = cache_alloc(c); heap.grants = -1;
    CHECK(none == NULL);
    CHECK_STR(slabs(c), "0 empty, 0 partial, 1 full");
    for (int i = 0; i < 4; i++) CHECK(intact(p[i], BIG, 'a'));
    object(c, BIG, 'b');
    CHECK_STR(slabs(c), "0 empty, 1 partial, 1 full");
    cache_delete(c);
    heap.grants = 0; c = cache_new(BIG, 4, SLAB); heap.grants = -1;
    CHECK(c == NULL);
}
TEST(delete_releases_everything)
{
    long before = heap.held; struct slab_cache *c = cache(BIG, 4); char *p[9];
    for (int i = 0; i < 9; i++) p[i] = object(c, BIG, 'a');
    cache_free(c, p[8]); cache_free(c, p[0]); /* one slab is empty, one partial, one full */
    cache_delete(c);
    CHECK_EQ(heap.held, before);
}
