#include "check.h"
#include "heap.h"

struct memory;
struct memory *memory_new(size_t pages, size_t small, size_t large);
void *page_alloc(struct memory *m, size_t pages);
bool page_free(struct memory *m, void *first);
void *object_alloc(struct memory *m, size_t size);
void object_free(struct memory *m, void *object);
size_t memory_largest(const struct memory *m);
void memory_delete(struct memory *m);

enum { PAGE = 4096, SMALL = 64, LARGE = 256 };
static struct memory *region(size_t pages) { struct memory *m = memory_new(pages, SMALL, LARGE); CHECK(m != NULL); return m; }
/* Pages or an object that must be granted, filled with a letter. */
static char *pages(struct memory *m, size_t n, char letter) { char *p = page_alloc(m, n); CHECK(p != NULL); CHECK_EQ((uintptr_t)p % PAGE, 0); memset(p, letter, n * PAGE); return p; }
static char *object(struct memory *m, size_t size, char letter) { char *p = object_alloc(m, size); CHECK(p != NULL); CHECK_EQ((uintptr_t)p % 8, 0); memset(p, letter, size); return p; }
/* Whether every byte is still that letter. */
static bool intact(const char *p, size_t size, char letter) { for (size_t i = 0; i < size; i++) if (p[i] != letter) return false; return true; }
static char *page_with(const char *object) { return (char *)((uintptr_t)object / PAGE * PAGE); }

TEST(all_pages_of_the_region_can_be_handed_out)
{
    struct memory *m = region(8); char *p[8], *low;
    CHECK_EQ(memory_largest(m), 8);
    for (int i = 0; i < 8; i++) p[i] = pages(m, 1, (char)('a' + i));
    CHECK_EQ(memory_largest(m), 0);
    CHECK(page_alloc(m, 1) == NULL);
    low = p[0]; for (int i = 1; i < 8; i++) if (p[i] < low) low = p[i];
    for (int i = 0; i < 8; i++) { CHECK(p[i] < low + 8 * PAGE); CHECK(intact(p[i], PAGE, (char)('a' + i))); }
    memory_delete(m);
}
TEST(a_request_for_three_pages_takes_four)
{
    struct memory *m = region(8); char *p = pages(m, 3, 'a');
    CHECK_EQ(memory_largest(m), 4);
    pages(m, 3, 'b');
    CHECK(page_alloc(m, 1) == NULL);
    CHECK(page_free(m, p));
    CHECK_EQ(memory_largest(m), 4);
    memory_delete(m);
}
TEST(objects_fill_one_page_before_they_take_another)
{
    struct memory *m = region(2); int n = (PAGE - 256) / SMALL; char *p[64];
    for (int i = 0; i < n; i++) p[i] = object(m, SMALL, (char)('!' + i));
    pages(m, 1, 'x'); /* the other page is still free */
    for (int i = 0; i < n; i++) CHECK(intact(p[i], SMALL, (char)('!' + i)));
    memory_delete(m);
}
TEST(two_sizes_live_side_by_side)
{
    struct memory *m = region(4); char *small[20], *large[20];
    for (int i = 0; i < 20; i++) { small[i] = object(m, SMALL, (char)('a' + i)); large[i] = object(m, LARGE, (char)('A' + i)); }
    for (int i = 0; i < 20; i += 2) { object_free(m, small[i]); object_free(m, large[i]); }
    for (int i = 0; i < 20; i += 2) { small[i] = object(m, SMALL, (char)('a' + i)); large[i] = object(m, LARGE, (char)('A' + i)); }
    for (int i = 0; i < 20; i++) { CHECK(intact(small[i], SMALL, (char)('a' + i))); CHECK(intact(large[i], LARGE, (char)('A' + i))); }
    memory_delete(m);
}
TEST(an_empty_slab_makes_room_for_a_page)
{
    struct memory *m = region(4); char *o = object(m, SMALL, 'o'), *p[3];
    for (int i = 0; i < 3; i++) p[i] = pages(m, 1, (char)('a' + i));
    CHECK(page_alloc(m, 1) == NULL);
    CHECK(intact(o, SMALL, 'o'));
    object_free(m, o);
    CHECK_EQ(pages(m, 1, 'x'), page_with(o)); /* the only page that is left */
    for (int i = 0; i < 3; i++) CHECK(intact(p[i], PAGE, (char)('a' + i)));
    memory_delete(m);
}
TEST(a_live_object_keeps_its_page_until_it_is_released)
{
    struct memory *m = region(8); char *a = object(m, SMALL, 'a'), *b = object(m, SMALL, 'b');
    CHECK_EQ(memory_largest(m), 4);
    CHECK(page_alloc(m, 8) == NULL);
    object_free(m, a);
    CHECK(page_alloc(m, 8) == NULL); /* b is in the same slab */
    CHECK(intact(b, SMALL, 'b'));
    object_free(m, b);
    pages(m, 8, 'x');
    memory_delete(m);
}
TEST(a_page_that_comes_back_can_complete_a_larger_block)
{
    struct memory *m = region(2); char *o = object(m, LARGE, 'o');
    CHECK(page_alloc(m, 2) == NULL);
    object_free(m, o);
    pages(m, 2, 'x');
    memory_delete(m);
}
TEST(all_empty_slabs_go_back_when_that_is_what_it_takes)
{
    struct memory *m = region(8); char *p[200]; int n = 0;
    while (n < 200 && (p[n] = object_alloc(m, n % 3 ? SMALL : LARGE))) n++;
    CHECK_EQ(n, 200); /* they fill at least five pages */
    for (int i = 0; i < n; i++) object_free(m, p[i]);
    pages(m, 8, 'x');
    memory_delete(m);
}
TEST(a_page_of_small_objects_can_become_one_of_large_ones)
{
    struct memory *m = region(1); char *o = object(m, SMALL, 'o');
    CHECK(object_alloc(m, LARGE) == NULL);
    CHECK(intact(o, SMALL, 'o'));
    object_free(m, o);
    o = object(m, LARGE, 'O');
    CHECK(object_alloc(m, SMALL) == NULL);
    object_free(m, o);
    object(m, SMALL, 'o');
    memory_delete(m);
}
TEST(without_a_free_page_there_is_no_new_slab)
{
    struct memory *m = region(2); char *p = pages(m, 2, 'p');
    CHECK(object_alloc(m, SMALL) == NULL);
    CHECK(intact(p, 2 * PAGE, 'p'));
    CHECK(page_free(m, p));
    object(m, SMALL, 'o');
    memory_delete(m);
}
TEST(only_a_granted_block_of_pages_can_be_freed)
{
    struct memory *m = region(8); static char elsewhere[2 * PAGE]; char *p = pages(m, 2, 'p'), *o = object(m, SMALL, 'o');
    CHECK(!page_free(m, NULL)); CHECK(!page_free(m, elsewhere)); CHECK(!page_free(m, p + 1)); CHECK(!page_free(m, p + PAGE));
    CHECK(!page_free(m, page_with(o))); /* this page belongs to a slab */
    CHECK(!page_free(m, o));
    CHECK(intact(p, 2 * PAGE, 'p')); CHECK(intact(o, SMALL, 'o'));
    CHECK(page_free(m, p));
    CHECK(!page_free(m, p));
    memory_delete(m);
}
TEST(nothing_and_too_much_are_refused)
{
    struct memory *m = region(4); size_t sizes[] = { 0, 5, 8, SIZE_MAX / 2 + 2, SIZE_MAX };
    for (size_t i = 0; i < sizeof sizes / sizeof *sizes; i++) CHECK(page_alloc(m, sizes[i]) == NULL);
    CHECK_EQ(memory_largest(m), 4);
    memory_delete(m);
}
/* Four thousand requests, the same every time. Everything that is live carries a letter. */
TEST(no_byte_ever_has_two_owners)
{
    enum { MOST = 400 }; struct memory *m = region(16); struct { char *p, letter; size_t size; bool page; } live[MOST]; int n = 0; unsigned dice = 5; char *low = NULL, *high = NULL;
    for (int step = 0; step < 4000; step++) {
        dice = dice * 1103515245u + 12345u; unsigned r = dice >> 16;
        if (n < MOST && r % 7 < (step / 500 % 2 ? 2u : 5u)) { /* now more come, now more go */
            unsigned what = r / 7 % 8; bool page = what == 0; size_t size = page ? (size_t)PAGE << r / 56 % 3 : what < 5 ? SMALL : LARGE;
            char *p = page ? page_alloc(m, size / PAGE) : object_alloc(m, size); if (!p) continue;
            char letter = (char)('!' + step % 90); memset(p, letter, size);
            if (!low || p < low) low = p;
            if (!high || p + size > high) high = p + size;
            live[n].p = p; live[n].letter = letter; live[n].size = size; live[n++].page = page;
        } else if (n) {
            int i = (int)(r / 7) % n; CHECK(intact(live[i].p, live[i].size, live[i].letter));
            if (live[i].page) CHECK(page_free(m, live[i].p)); else object_free(m, live[i].p);
            live[i] = live[--n];
        }
    }
    CHECK(high - low <= 16 * PAGE);
    while (n) { n--; CHECK(intact(live[n].p, live[n].size, live[n].letter)); if (live[n].page) CHECK(page_free(m, live[n].p)); else object_free(m, live[n].p); }
    pages(m, 16, 'x');
    memory_delete(m);
}
TEST(delete_releases_everything)
{
    long before = heap.held; struct memory *m = region(4); object(m, SMALL, 'o'); pages(m, 2, 'p');
    memory_delete(m);
    CHECK_EQ(heap.held, before);
    for (int granted = 0; granted < 5; granted++) {
        heap.grants = granted; /* so many requests succeed, the next one fails */
        m = memory_new(4, SMALL, LARGE); heap.grants = -1;
        if (granted == 0) CHECK(m == NULL);
        if (m) memory_delete(m);
        CHECK_EQ(heap.held, before);
    }
}
