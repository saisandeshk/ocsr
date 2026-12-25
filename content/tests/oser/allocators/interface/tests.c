#include "check.h"
#include "heap.h"

/* Weak: the array can be tested before the program uses an arena or a free list. */
#pragma weak arena_new
#pragma weak arena_mark
#pragma weak arena_free
#pragma weak freelist_new
#pragma weak freelist_holes
#pragma weak freelist_free
struct arena;
struct arena *arena_new(size_t capacity);
size_t arena_mark(const struct arena *a);
void arena_free(struct arena *a);
struct freelist;
struct freelist *freelist_new(size_t bytes);
size_t freelist_holes(const struct freelist *f, size_t *sizes, size_t max);
void freelist_free(struct freelist *f);

struct allocator_ops { void *(*allocate)(void *context, size_t bytes, size_t alignment); void (*release)(void *context, void *block); };
struct allocator { const struct allocator_ops *ops; void *context; };
struct array { unsigned char *bytes; size_t length, capacity; struct allocator from; };
struct allocator arena_allocator(struct arena *a);
struct allocator freelist_allocator(struct freelist *f);
bool array_init(struct array *a, struct allocator from);
bool array_push(struct array *a, unsigned char byte);
void array_free(struct array *a);

/* An allocator that writes down what it is asked for, and refuses the request with the number `refuse`. */
struct notes {
    int requests, releases, refuse;
    size_t bytes[16], alignment[16];
    void *released;
};
static void *note_request(void *context, size_t bytes, size_t alignment)
{
    struct notes *n = context;
    CHECK(n->requests < 16);
    n->bytes[n->requests] = bytes;
    n->alignment[n->requests] = alignment;
    return ++n->requests == n->refuse ? NULL : malloc(bytes);
}
static void note_release(void *context, void *block)
{
    struct notes *n = context;
    n->releases++;
    n->released = block;
    free(block);
}
static const struct allocator_ops noting = { note_request, note_release }, never_releasing = { note_request, NULL };

static struct array array_from(struct allocator from)
{
    struct array a;
    memset(&a, 0xA5, sizeof a);
    CHECK(array_init(&a, from));
    return a;
}
static void push_all(struct array *a, const char *text)
{
    for (; *text; text++) CHECK(array_push(a, *text));
}
static struct arena *arena_of(size_t capacity)
{
    bool the_program_uses_arena_c = arena_new && arena_mark && arena_free;
    CHECK(the_program_uses_arena_c);
    struct arena *a = arena_new(capacity);
    CHECK(a != NULL);
    return a;
}
static struct freelist *region(size_t bytes)
{
    bool the_program_uses_first_fit_c = freelist_new && freelist_holes && freelist_free;
    CHECK(the_program_uses_first_fit_c);
    struct freelist *f = freelist_new(bytes);
    CHECK(f != NULL);
    return f;
}

TEST(a_new_array_has_room_for_four_bytes)
{
    struct notes n = { 0 };
    struct array a = array_from((struct allocator){ &noting, &n });
    CHECK_EQ(a.length, 0);
    CHECK_EQ(a.capacity, 4);
    CHECK_EQ(n.requests, 1);
    CHECK_EQ(n.bytes[0], 4);
    array_free(&a);
}
TEST(bytes_are_kept_in_their_order)
{
    struct notes n = { 0 };
    struct array a = array_from((struct allocator){ &noting, &n });
    push_all(&a, "abcd");
    CHECK_EQ(a.length, 4);
    CHECK_MEM(a.bytes, "abcd", 4);
    CHECK_EQ(n.requests, 1); /* four fit without growing */
    array_free(&a);
}
TEST(the_byte_that_does_not_fit_doubles_the_room)
{
    struct notes n = { 0 };
    struct array a = array_from((struct allocator){ &noting, &n });
    push_all(&a, "abcde");
    CHECK_EQ(a.length, 5);
    CHECK_EQ(a.capacity, 8);
    CHECK_MEM(a.bytes, "abcde", 5);
    push_all(&a, "fghijklmnopq");
    CHECK_EQ(a.length, 17);
    CHECK_EQ(a.capacity, 32);
    CHECK_MEM(a.bytes, "abcdefghijklmnopq", 17);
    CHECK_EQ(n.requests, 4);
    for (int i = 0; i < 4; i++) {
        CHECK_EQ(n.bytes[i], 4 << i);
        CHECK_EQ(n.alignment[i], _Alignof(void *));
    }
    array_free(&a);
}
TEST(after_growing_the_old_block_goes_back_to_its_allocator)
{
    struct notes n = { 0 };
    struct array a = array_from((struct allocator){ &noting, &n });
    push_all(&a, "abcd");
    void *old = a.bytes;
    CHECK_EQ(n.releases, 0);
    push_all(&a, "e");
    CHECK_EQ(n.releases, 1);
    CHECK_EQ(n.released, old);
    array_free(&a);
    heap_check();
}
TEST(a_freed_array_gives_its_block_back)
{
    long held = heap.held;
    struct notes n = { 0 };
    struct array a = array_from((struct allocator){ &noting, &n });
    push_all(&a, "abcdef");
    void *last = a.bytes;
    array_free(&a);
    CHECK_EQ(n.releases, 2);
    CHECK_EQ(n.released, last);
    CHECK_EQ(heap.held, held);
}
TEST(an_allocator_that_cannot_release_is_not_asked_to)
{
    struct notes n = { 0 };
    struct array a = array_from((struct allocator){ &never_releasing, &n });
    push_all(&a, "abcdefghi");
    CHECK_MEM(a.bytes, "abcdefghi", 9);
    array_free(&a);
    CHECK_EQ(n.requests, 3);
}
TEST(an_array_that_cannot_grow_is_as_it_was)
{
    struct notes n = { .refuse = 2 };
    struct array a = array_from((struct allocator){ &noting, &n });
    push_all(&a, "abcd");
    unsigned char *before = a.bytes;
    CHECK(!array_push(&a, 'e'));
    CHECK_EQ(a.bytes, before);
    CHECK_EQ(a.length, 4);
    CHECK_EQ(a.capacity, 4);
    CHECK_MEM(a.bytes, "abcd", 4);
    CHECK_EQ(n.releases, 0);
    CHECK(array_push(&a, 'e')); /* the third request is granted */
    CHECK_MEM(a.bytes, "abcde", 5);
    array_free(&a);
}
TEST(without_the_first_block_there_is_no_array)
{
    struct notes n = { .refuse = 1 };
    struct array a;
    CHECK(!array_init(&a, (struct allocator){ &noting, &n }));
    CHECK_EQ(n.requests, 1);
    CHECK_EQ(n.releases, 0);
}
TEST(every_array_keeps_to_its_own_allocator)
{
    struct notes n = { 0 }, m = { 0 };
    struct array a = array_from((struct allocator){ &noting, &n }), b = array_from((struct allocator){ &noting, &m });
    push_all(&a, "abcde");
    CHECK_EQ(n.requests, 2);
    CHECK_EQ(m.requests, 1);
    array_free(&a);
    CHECK_EQ(m.releases, 0);
    array_free(&b);
    CHECK_EQ(n.releases, 2);
    CHECK_EQ(m.releases, 1);
}
TEST(two_arrays_can_share_an_arena)
{
    struct arena *shared = arena_of(1000);
    struct allocator from = arena_allocator(shared);
    CHECK(from.ops != NULL);
    CHECK(from.ops->release == NULL); /* only the owner releases, all at once */
    struct array a = array_from(from), b = array_from(from);
    push_all(&a, "abcdef");
    push_all(&b, "ghijklmnop");
    size_t used = arena_mark(shared);
    array_free(&a);
    CHECK_EQ(arena_mark(shared), used);
    CHECK_MEM(b.bytes, "ghijklmnop", 10);
    array_free(&b);
    arena_free(shared);
}
TEST(two_arenas_keep_separate_positions)
{
    struct arena *one = arena_of(16), *two = arena_of(16);
    struct allocator from_one = arena_allocator(one), from_two = arena_allocator(two);
    CHECK(from_one.ops != NULL && from_two.ops != NULL);
    CHECK(from_one.ops->allocate(from_one.context, 16, 8) != NULL);
    CHECK(from_one.ops->allocate(from_one.context, 1, 1) == NULL);
    CHECK(from_two.ops->allocate(from_two.context, 16, 8) != NULL);
    arena_free(one);
    arena_free(two);
}
TEST(the_free_list_gets_every_block_back)
{
    struct freelist *f = region(4096);
    size_t whole = 0, hole = 0;
    freelist_holes(f, &whole, 1);
    struct allocator from = freelist_allocator(f);
    CHECK(from.ops != NULL);
    CHECK(from.ops->release != NULL);
    struct array a = array_from(from);
    push_all(&a, "abcdefghijklmnopq");
    CHECK_MEM(a.bytes, "abcdefghijklmnopq", 17);
    array_free(&a);
    CHECK_EQ(freelist_holes(f, &hole, 1), 1);
    CHECK_EQ(hole, whole);
    freelist_free(f);
}

/* Asks for what cannot be. */
static void ask(struct allocator from)
{
    CHECK(from.ops != NULL);
    static const size_t bad[] = { 0, 3, 5, 6, 7, 12, 24, 100, SIZE_MAX };
    CHECK(from.ops->allocate(from.context, 0, 8) == NULL);
    for (size_t i = 0; i < sizeof bad / sizeof *bad; i++) CHECK(from.ops->allocate(from.context, 8, bad[i]) == NULL);
    for (size_t less = 0; less < 100; less++) CHECK(from.ops->allocate(from.context, SIZE_MAX - less, 8) == NULL);
}
TEST(the_arena_refuses_what_makes_no_sense_and_loses_no_byte)
{
    struct arena *a = arena_of(1000);
    size_t mark = arena_mark(a);
    ask(arena_allocator(a));
    CHECK_EQ(arena_mark(a), mark);
    arena_free(a);
}
TEST(the_free_list_refuses_what_makes_no_sense_and_loses_no_byte)
{
    struct freelist *f = region(1000);
    size_t before = 0, after = 0;
    freelist_holes(f, &before, 1);
    ask(freelist_allocator(f));
    CHECK_EQ(freelist_holes(f, &after, 1), 1);
    CHECK_EQ(after, before);
    freelist_free(f);
}
TEST(a_block_has_the_alignment_asked_for_or_there_is_none)
{
    /* The free list aligns to 16. For more it can do extra work or refuse, but not ignore it. */
    struct arena *a = arena_of(20000);
    struct freelist *f = region(20000);
    struct allocator from[] = { arena_allocator(a), freelist_allocator(f) };
    for (int i = 0; i < 2; i++)
        for (size_t alignment = 1; alignment <= 4096; alignment *= 2) {
            CHECK(from[i].ops != NULL);
            void *p = from[i].ops->allocate(from[i].context, 8, alignment);
            CHECK(p != NULL || (i == 1 && alignment > 16));
            CHECK_EQ((uintptr_t)p % alignment, 0);
        }
    arena_free(a);
    freelist_free(f);
}
