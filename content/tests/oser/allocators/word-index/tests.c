#include "check.h"
#include "heap.h"

/* Weak: the pool can be tested before the program uses an arena or a free list. */
#pragma weak arena_new
#pragma weak arena_alloc
#pragma weak arena_reset
#pragma weak arena_free
#pragma weak freelist_new
#pragma weak freelist_holes
#pragma weak freelist_free
struct arena;
struct arena *arena_new(size_t capacity);
void *arena_alloc(struct arena *a, size_t size, size_t alignment);
void arena_reset(struct arena *a);
void arena_free(struct arena *a);
struct freelist;
struct freelist *freelist_new(size_t bytes);
size_t freelist_holes(const struct freelist *f, size_t *sizes, size_t max);
void freelist_free(struct freelist *f);

struct allocator_ops { void *(*allocate)(void *context, size_t bytes, size_t alignment); void (*release)(void *context, void *block); };
struct allocator { const struct allocator_ops *ops; void *context; size_t exact, alignment; };
struct allocator arena_allocator(struct arena *a);
struct allocator freelist_allocator(struct freelist *f);
struct pool;
struct pool *pool_new(size_t slots);
struct allocator pool_allocator(struct pool *p);
void pool_free(struct pool *p);
struct index;
struct index *index_new(struct allocator temporary, struct allocator records, struct allocator spellings);
bool index_line(struct index *x, const char *line);
size_t index_count(const struct index *x, const char *word);
bool index_remove(struct index *x, const char *word);
void index_free(struct index *x);

/* An allocator of the tests: it counts, and refuses while it is told to. */
struct notes { int requests, live; bool refuse; };
static void *note_request(void *context, size_t bytes, size_t alignment)
{
    struct notes *n = context;
    (void)alignment;
    if (n->refuse) return NULL;
    n->requests++;
    n->live++;
    return malloc(bytes);
}
static void note_release(void *context, void *block)
{
    ((struct notes *)context)->live--;
    free(block);
}
static const struct allocator_ops noting = { note_request, note_release }, never_releasing = { note_request, NULL };
static struct allocator noted(struct notes *n) { return (struct allocator){ &noting, n, 0, 16 }; }

enum { LINE = 300 };
static struct arena *lines;
static struct arena *line_arena(void)
{
    bool the_program_uses_arena_c = arena_new && arena_alloc && arena_reset && arena_free;
    CHECK(the_program_uses_arena_c);
    lines = arena_new(LINE);
    CHECK(lines != NULL);
    return lines;
}
static struct freelist *region(size_t bytes)
{
    bool the_program_uses_first_fit_c = freelist_new && freelist_holes && freelist_free;
    CHECK(the_program_uses_first_fit_c);
    struct freelist *f = freelist_new(bytes);
    CHECK(f != NULL);
    return f;
}
static struct pool *pool_of(size_t slots)
{
    struct pool *p = pool_new(slots);
    CHECK(p != NULL);
    return p;
}
static struct index *index_with(struct allocator records, struct allocator spellings)
{
    struct index *x = index_new(arena_allocator(line_arena()), records, spellings);
    CHECK(x != NULL);
    return x;
}
/* Reads a line as a program does: afterwards the line and the arena hold something else. */
static bool reads(struct index *x, const char *text)
{
    char line[LINE + 100];
    snprintf(line, sizeof line, "%s", text);
    bool ok = index_line(x, line);
    memset(line, '?', sizeof line);
    arena_reset(lines);
    char *all = arena_alloc(lines, LINE, 1);
    CHECK(all != NULL);
    memset(all, '?', LINE);
    arena_reset(lines);
    return ok;
}

TEST(the_pool_has_a_slot_for_each_record)
{
    struct pool *p = pool_of(2);
    struct allocator a = pool_allocator(p);
    CHECK(a.ops != NULL && a.ops->release != NULL);
    CHECK(a.exact > 0);
    void *one = a.ops->allocate(a.context, a.exact, a.alignment), *two = a.ops->allocate(a.context, a.exact, 1);
    CHECK(one != NULL && two != NULL && one != two);
    CHECK_EQ((uintptr_t)one % a.alignment, 0);
    CHECK_EQ((uintptr_t)two % a.alignment, 0);
    CHECK(a.ops->allocate(a.context, a.exact, 1) == NULL);
    memset(one, 1, a.exact);
    memset(two, 2, a.exact);
    a.ops->release(a.context, one);
    CHECK(a.ops->allocate(a.context, a.exact, 1) != NULL);
    pool_free(p);
}
TEST(a_request_the_pool_cannot_serve_takes_no_slot)
{
    struct pool *p = pool_of(1);
    struct allocator a = pool_allocator(p);
    CHECK(a.ops != NULL && a.exact > 0);
    CHECK(a.ops->allocate(a.context, a.exact + 1, 1) == NULL);
    CHECK(a.ops->allocate(a.context, a.exact - 1, 1) == NULL);
    CHECK(a.ops->allocate(a.context, a.exact, a.alignment * 2) == NULL);
    CHECK(a.ops->allocate(a.context, a.exact, a.alignment) != NULL);
    pool_free(p);
}
TEST(every_word_of_a_line_is_counted)
{
    struct notes records = { 0 }, spellings = { 0 };
    struct index *x = index_with(noted(&records), noted(&spellings));
    CHECK(reads(x, "red blue red"));
    CHECK_EQ(index_count(x, "red"), 2);
    CHECK_EQ(index_count(x, "blue"), 1);
    CHECK_EQ(index_count(x, "green"), 0);
    index_free(x);
}
TEST(any_number_of_blanks_separates_words)
{
    struct notes records = { 0 }, spellings = { 0 };
    struct index *x = index_with(noted(&records), noted(&spellings));
    CHECK(reads(x, "  red   blue "));
    CHECK(reads(x, ""));
    CHECK(reads(x, "   "));
    CHECK_EQ(index_count(x, "red"), 1);
    CHECK_EQ(index_count(x, "blue"), 1);
    CHECK_EQ(records.live, 2);
    index_free(x);
}
TEST(a_word_and_its_count_survive_the_reset_of_the_arena)
{
    struct notes records = { 0 }, spellings = { 0 };
    struct index *x = index_with(noted(&records), noted(&spellings));
    CHECK(reads(x, "red red"));
    CHECK_EQ(index_count(x, "red"), 2);
    for (int i = 0; i < 50; i++) CHECK(reads(x, i % 2 ? "blue red" : "green"));
    CHECK_EQ(index_count(x, "red"), 27);
    CHECK_EQ(index_count(x, "blue"), 25);
    CHECK_EQ(index_count(x, "green"), 25);
    index_free(x);
}
TEST(a_word_has_one_record_and_one_spelling)
{
    struct notes records = { 0 }, spellings = { 0 };
    struct index *x = index_with(noted(&records), noted(&spellings));
    CHECK(reads(x, "red red red") && reads(x, "red"));
    CHECK_EQ(records.requests, 1);
    CHECK_EQ(spellings.requests, 1);
    index_free(x);
}
TEST(a_removed_word_gives_back_its_record_and_its_spelling)
{
    struct notes records = { 0 }, spellings = { 0 };
    struct index *x = index_with(noted(&records), noted(&spellings));
    CHECK(reads(x, "red blue green red"));
    CHECK(!index_remove(x, "yellow"));
    CHECK(index_remove(x, "red"));
    CHECK_EQ(records.live, 2);
    CHECK_EQ(spellings.live, 2);
    CHECK_EQ(index_count(x, "red"), 0);
    CHECK(!index_remove(x, "red"));
    CHECK_EQ(index_count(x, "blue"), 1);
    CHECK_EQ(index_count(x, "green"), 1);
    CHECK(reads(x, "red"));
    CHECK_EQ(index_count(x, "red"), 1); /* it begins again */
    index_free(x);
    heap_check();
}
TEST(words_can_be_removed_in_any_order)
{
    static const char *words[] = { "red", "blue", "green" };
    for (int first = 0; first < 3; first++)
        for (int step = 1; step < 3; step++) {
            struct notes records = { 0 }, spellings = { 0 };
            struct index *x = index_with(noted(&records), noted(&spellings));
            CHECK(reads(x, "red blue green"));
            for (int i = 0; i < 3; i++) {
                CHECK(index_remove(x, words[(first + i * step) % 3]));
                for (int k = 0; k < 3; k++) CHECK_EQ(index_count(x, words[(first + k * step) % 3]), k > i);
            }
            index_free(x);
        }
}
TEST(a_freed_index_gives_everything_back)
{
    long held = heap.held;
    struct notes records = { 0 }, spellings = { 0 };
    struct index *x = index_with(noted(&records), noted(&spellings));
    CHECK(reads(x, "red blue green red"));
    index_free(x);
    CHECK_EQ(records.live, 0);
    CHECK_EQ(spellings.live, 0);
    arena_free(lines);
    CHECK_EQ(heap.held, held);
}
TEST(when_there_is_no_room_for_a_spelling_the_record_goes_back)
{
    struct pool *p = pool_of(2);
    struct notes spellings = { 0 };
    struct index *x = index_with(pool_allocator(p), noted(&spellings));
    CHECK(reads(x, "red red"));
    spellings.refuse = true;
    CHECK(!reads(x, "blue"));
    CHECK_EQ(index_count(x, "blue"), 0);
    CHECK_EQ(index_count(x, "red"), 2);
    spellings.refuse = false;
    CHECK(reads(x, "blue")); /* the second slot is still there */
    CHECK_EQ(index_count(x, "blue"), 1);
    CHECK_EQ(index_count(x, "red"), 2);
    index_free(x);
    pool_free(p);
}
TEST(when_there_is_no_room_for_a_record_no_spelling_stays)
{
    struct pool *p = pool_of(1);
    struct notes spellings = { 0 };
    struct index *x = index_with(pool_allocator(p), noted(&spellings));
    CHECK(reads(x, "red"));
    CHECK(!reads(x, "blue"));
    CHECK_EQ(spellings.live, 1);
    CHECK_EQ(index_count(x, "blue"), 0);
    CHECK(reads(x, "red")); /* a known word needs no room */
    CHECK_EQ(index_count(x, "red"), 2);
    CHECK(index_remove(x, "red"));
    CHECK(reads(x, "blue"));
    CHECK_EQ(index_count(x, "blue"), 1);
    index_free(x);
    pool_free(p);
}
TEST(a_line_that_does_not_fit_in_the_arena_changes_no_earlier_count)
{
    struct notes records = { 0 }, spellings = { 0 };
    struct index *x = index_with(noted(&records), noted(&spellings));
    char longer[LINE + 50];
    memset(longer, 'a', sizeof longer);
    longer[sizeof longer - 1] = 0;
    CHECK(reads(x, "red red"));
    CHECK(!reads(x, longer));
    CHECK_EQ(index_count(x, longer), 0);
    CHECK_EQ(index_count(x, "red"), 2);
    CHECK_EQ(records.live, 1);
    CHECK_EQ(spellings.live, 1);
    index_free(x);
}
TEST(an_allocator_that_cannot_do_its_part_is_refused)
{
    long held = heap.held;
    struct notes n = { 0 };
    struct allocator any = noted(&n), no_release = { &never_releasing, &n, 0, 16 };
    struct allocator one_byte = { &noting, &n, 1, 16 }, unaligned = { &noting, &n, 0, 1 };
    CHECK(index_new(any, no_release, any) == NULL);
    CHECK(index_new(any, any, no_release) == NULL);
    CHECK(index_new(any, one_byte, any) == NULL); /* no record is that small */
    CHECK(index_new(any, any, one_byte) == NULL);
    CHECK(index_new(one_byte, any, any) == NULL);
    CHECK(index_new(any, unaligned, any) == NULL);
    CHECK_EQ(n.live, 0);
    CHECK_EQ(heap.held, held);
    struct index *x = index_new(no_release, any, any); /* these can */
    CHECK(x != NULL);
    index_free(x);
}
TEST(a_free_list_for_both_gives_the_same_counts)
{
    static const char *text[] = { "one two three", "two three", "three four four four", "" };
    static const char *words[] = { "one", "two", "three", "four", "five" };
    struct pool *p = pool_of(10);
    struct freelist *f = region(4096), *both = region(4096);
    size_t counts[2][5], before = 0, after = 0;
    freelist_holes(both, &before, 1);
    for (int run = 0; run < 2; run++) {
        struct allocator shared = freelist_allocator(both);
        struct index *x = run ? index_with(shared, shared) : index_with(pool_allocator(p), freelist_allocator(f));
        for (int i = 0; i < 4; i++) CHECK(reads(x, text[i]));
        for (int i = 0; i < 5; i++) counts[run][i] = index_count(x, words[i]);
        index_free(x);
    }
    static const size_t want[] = { 1, 2, 3, 3, 0 };
    for (int i = 0; i < 5; i++) {
        CHECK_EQ(counts[0][i], want[i]);
        CHECK_EQ(counts[1][i], want[i]);
    }
    CHECK_EQ(freelist_holes(both, &after, 1), 1);
    CHECK_EQ(after, before);
    pool_free(p);
    freelist_free(f);
    freelist_free(both);
}
TEST(the_room_of_removed_words_is_used_for_a_longer_one)
{
    struct notes records = { 0 };
    struct freelist *f = region(1024);
    struct index *x = index_with(noted(&records), freelist_allocator(f));
    char word[101] = "", longer[181];
    int fit = 0;
    for (; fit < 20; fit++) {
        memset(word, 'a' + fit, 100);
        if (!reads(x, word)) break;
    }
    CHECK(fit >= 4 && fit < 11);
    memset(longer, 'z', 180);
    longer[180] = 0;
    CHECK(!reads(x, longer));
    for (int i = 1; i <= 2; i++) {
        memset(word, 'a' + i, 100);
        CHECK(index_remove(x, word));
    }
    CHECK(reads(x, longer));
    CHECK_EQ(index_count(x, longer), 1);
    for (int i = 0; i < fit; i++) {
        memset(word, 'a' + i, 100);
        CHECK_EQ(index_count(x, word), i != 1 && i != 2);
    }
    index_free(x);
    freelist_free(f);
}
