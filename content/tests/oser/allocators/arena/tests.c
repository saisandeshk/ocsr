#include "check.h"
#include "heap.h"

struct arena;
struct arena *arena_new(size_t capacity);
void *arena_alloc(struct arena *a, size_t size, size_t alignment);
size_t arena_mark(const struct arena *a);
void arena_rewind(struct arena *a, size_t mark);
void arena_reset(struct arena *a);
void arena_free(struct arena *a);

static struct arena *arena_of(size_t capacity)
{
    struct arena *a = arena_new(capacity);
    CHECK(a != NULL);
    return a;
}
/* A copy of a text in the arena. */
static char *keep(struct arena *a, const char *text)
{
    char *p = arena_alloc(a, strlen(text) + 1, 1);
    CHECK(p != NULL);
    return strcpy(p, text);
}

TEST(what_is_handed_out_can_be_used)
{
    struct arena *a = arena_of(100);
    char *red = keep(a, "red"), *blue = keep(a, "blue");
    CHECK_STR(red, "red");
    CHECK_STR(blue, "blue");
    arena_free(a);
}
TEST(every_piece_begins_at_its_alignment)
{
    struct arena *a = arena_of(1000);
    static const size_t alignments[] = { 1, 8, 1, 2, 1, 4, 1, 16, 1, 64 };
    for (int i = 0; i < 10; i++) {
        void *p = arena_alloc(a, 1, alignments[i]);
        CHECK(p != NULL);
        CHECK_EQ((uintptr_t)p % alignments[i], 0);
    }
    arena_free(a);
}
TEST(the_last_byte_can_be_handed_out_too)
{
    struct arena *a = arena_of(10);
    for (int i = 0; i < 10; i++) CHECK(arena_alloc(a, 1, 1) != NULL);
    CHECK(arena_alloc(a, 1, 1) == NULL);
    arena_free(a);
}
TEST(padding_counts_against_the_capacity)
{
    struct arena *a = arena_of(15);
    CHECK(arena_alloc(a, 5, 1) != NULL);
    /* Ten bytes are left. Three of them are padding. */
    CHECK(arena_alloc(a, 8, 8) == NULL);
    CHECK(arena_alloc(a, 7, 8) != NULL);
    arena_free(a);
}
TEST(a_request_that_does_not_fit_changes_nothing)
{
    struct arena *a = arena_of(16);
    char *red = keep(a, "red");
    CHECK(arena_alloc(a, 13, 1) == NULL);
    CHECK(arena_alloc(a, 100, 8) == NULL);
    CHECK(arena_alloc(a, 12, 1) != NULL); /* all that was left is left */
    CHECK_STR(red, "red");
    arena_free(a);
}
TEST(a_reset_arena_is_empty_again)
{
    struct arena *a = arena_of(64);
    for (int round = 0; round < 100; round++) {
        char *p = arena_alloc(a, 64, 8);
        CHECK(p != NULL);
        memset(p, round, 64);
        CHECK(arena_alloc(a, 1, 1) == NULL);
        arena_reset(a);
    }
    arena_free(a);
}
TEST(rewinding_keeps_what_is_older_than_the_checkpoint)
{
    struct arena *a = arena_of(24);
    char *name = keep(a, "notes.txt");
    size_t mark = arena_mark(a);
    static const char *lines[][2] = { { "red", "green" }, { "yellow", "blue" }, { "a", "b" } };
    for (int i = 0; i < 3; i++) {
        char *first = keep(a, lines[i][0]), *second = keep(a, lines[i][1]);
        CHECK_STR(first, lines[i][0]);
        CHECK_STR(second, lines[i][1]);
        arena_rewind(a, mark);
    }
    CHECK_STR(name, "notes.txt");
    char *rest = arena_alloc(a, 14, 1);
    CHECK(rest != NULL); /* everything after the name is there again */
    memset(rest, 'x', 14);
    CHECK_STR(name, "notes.txt");
    arena_free(a);
}
TEST(checkpoints_can_be_nested)
{
    struct arena *a = arena_of(12);
    char *red = keep(a, "red");
    size_t outer = arena_mark(a);
    char *fig = keep(a, "fig");
    size_t inner = arena_mark(a);
    keep(a, "sky");
    arena_rewind(a, inner);
    CHECK(arena_alloc(a, 5, 1) == NULL);
    CHECK_STR(fig, "fig");
    keep(a, "sea");
    arena_rewind(a, outer);
    CHECK(arena_alloc(a, 9, 1) == NULL);
    CHECK(arena_alloc(a, 8, 1) != NULL);
    CHECK_STR(red, "red");
    arena_free(a);
}
TEST(two_arenas_do_not_know_each_other)
{
    struct arena *a = arena_of(8), *b = arena_of(8);
    keep(a, "red");
    char *blue = keep(b, "blue");
    arena_reset(a);
    char *fig = keep(a, "fig");
    CHECK_STR(blue, "blue");
    CHECK_STR(fig, "fig");
    arena_free(a);
    CHECK_STR(blue, "blue");
    arena_free(b);
}
TEST(an_alignment_can_be_larger_than_that_of_the_block)
{
    for (int i = 0; i < 4; i++) {
        struct arena *a = arena_of(3 * 4096); /* not freed: the next one begins elsewhere */
        CHECK(arena_alloc(a, 1, 1) != NULL);
        for (size_t alignment = 32; alignment <= 4096; alignment *= 2) {
            char *p = arena_alloc(a, 1, alignment);
            CHECK(p != NULL);
            CHECK_EQ((uintptr_t)p % alignment, 0);
        }
    }
}
TEST(a_size_that_cannot_be_is_refused)
{
    struct arena *a = arena_of(64);
    char *red = keep(a, "red");
    for (size_t less = 0; less < 100; less++) {
        CHECK(arena_alloc(a, SIZE_MAX - less, 1) == NULL);
        CHECK(arena_alloc(a, SIZE_MAX - less, 16) == NULL);
    }
    CHECK(arena_alloc(a, 60, 1) != NULL);
    CHECK_STR(red, "red");
    arena_free(a);
}
TEST(only_a_new_arena_asks_for_memory_and_all_of_it_is_released)
{
    long held = heap.held;
    struct arena *a = arena_of(100);
    long taken = heap.taken;
    for (int i = 0; i < 9; i++) CHECK(arena_alloc(a, 10, 1) != NULL);
    CHECK(arena_alloc(a, 100, 1) == NULL);
    arena_reset(a);
    CHECK(arena_alloc(a, 100, 1) != NULL);
    CHECK_EQ(heap.taken, taken);
    arena_free(a);
    CHECK_EQ(heap.held, held);
}
TEST(without_memory_there_is_no_arena)
{
    long held = heap.held;
    struct arena *a = NULL;
    for (int grants = 0; a == NULL && grants < 10; grants++) {
        CHECK_EQ(heap.held, held); /* half an arena is released */
        heap.grants = grants;
        a = arena_new(100);
        heap.grants = -1;
        if (grants == 0) CHECK(a == NULL);
    }
    CHECK(a != NULL);
    arena_free(a);
    CHECK_EQ(heap.held, held);
}
