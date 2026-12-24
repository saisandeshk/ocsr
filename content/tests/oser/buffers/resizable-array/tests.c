#include "check.h"
#include "heap.h"

struct bytes;
struct bytes *bytes_new(void);
bool bytes_append(struct bytes *b, unsigned char byte);
bool bytes_get(const struct bytes *b, size_t at, unsigned char *byte);
size_t bytes_length(const struct bytes *b);
size_t bytes_capacity(const struct bytes *b);
void bytes_free(struct bytes *b);

static void append_all(struct bytes *b, const char *text, size_t size)
{
    for (size_t i = 0; i < size; i++) CHECK(bytes_append(b, (unsigned char)text[i]));
}
/* All that is stored, read position by position. */
static const char *stored(const struct bytes *b)
{
    static unsigned char text[1024]; size_t length = bytes_length(b); CHECK(length < sizeof text);
    for (size_t at = 0; at < length; at++) CHECK(bytes_get(b, at, &text[at]));
    text[length] = 0; return (char *)text;
}

TEST(a_new_array_is_empty)
{
    struct bytes *b = bytes_new(); unsigned char byte;
    CHECK(b != NULL);
    CHECK_EQ(bytes_length(b), 0);
    CHECK(!bytes_get(b, 0, &byte));
    bytes_free(b);
}
TEST(bytes_come_back_by_position)
{
    struct bytes *b = bytes_new(); unsigned char byte = 0;
    append_all(b, "abc", 3);
    CHECK_EQ(bytes_length(b), 3);
    CHECK(bytes_get(b, 1, &byte)); CHECK_EQ(byte, 'b');
    CHECK(bytes_get(b, 0, &byte)); CHECK_EQ(byte, 'a');
    CHECK(bytes_get(b, 2, &byte)); CHECK_EQ(byte, 'c');
    bytes_free(b);
}
TEST(four_bytes_fit_and_the_fifth_makes_it_grow)
{
    struct bytes *b = bytes_new();
    append_all(b, "wxyz", 4);
    CHECK_EQ(bytes_capacity(b), 4);
    append_all(b, "!", 1);
    CHECK_EQ(bytes_length(b), 5);
    CHECK(bytes_capacity(b) >= 5);
    CHECK_STR(stored(b), "wxyz!");
    bytes_free(b);
}
TEST(room_that_is_not_used_yet_holds_no_bytes)
{
    struct bytes *b = bytes_new(); unsigned char byte;
    append_all(b, "ab", 2);
    CHECK(!bytes_get(b, 2, &byte));
    CHECK(!bytes_get(b, 3, &byte));
    CHECK(!bytes_get(b, SIZE_MAX, &byte));
    bytes_free(b);
}
TEST(a_zero_byte_is_a_byte_like_any_other)
{
    struct bytes *b = bytes_new(); unsigned char byte = 1;
    append_all(b, "a\0b\0", 4);
    CHECK_EQ(bytes_length(b), 4);
    CHECK(bytes_get(b, 1, &byte)); CHECK_EQ(byte, 0);
    CHECK(bytes_get(b, 2, &byte)); CHECK_EQ(byte, 'b');
    bytes_free(b);
}
TEST(all_256_values_survive_growing)
{
    struct bytes *b = bytes_new(); unsigned char byte = 0;
    for (int value = 0; value < 256; value++) CHECK(bytes_append(b, (unsigned char)value));
    CHECK_EQ(bytes_length(b), 256);
    for (int value = 0; value < 256; value++) { CHECK(bytes_get(b, (size_t)value, &byte)); CHECK_EQ(byte, value); }
    bytes_free(b);
}
TEST(two_arrays_do_not_share_anything)
{
    struct bytes *a = bytes_new(), *b = bytes_new();
    append_all(a, "first", 5); append_all(b, "second", 6);
    CHECK_STR(stored(a), "first");
    bytes_free(a);
    CHECK_STR(stored(b), "second");
    bytes_free(b);
}
TEST(a_hundred_thousand_appends_copy_few_bytes)
{
    struct bytes *b = bytes_new(); size_t appended = 100000, copied = 0;
    for (size_t i = 0; i < appended; i++) {
        size_t before = bytes_capacity(b);
        CHECK(bytes_append(b, (unsigned char)i));
        if (bytes_capacity(b) != before) copied += i; /* growing moves the i bytes that are there */
        CHECK(copied < 10 * appended);
    }
    bytes_free(b);
}
TEST(when_growing_is_refused_nothing_changes)
{
    struct bytes *b = bytes_new();
    append_all(b, "a", 1);
    while (bytes_length(b) < bytes_capacity(b)) append_all(b, "b", 1);
    size_t length = bytes_length(b), capacity = bytes_capacity(b); char before[1024]; strcpy(before, stored(b));
    heap.grants = 0; /* from here on malloc and realloc return NULL */
    CHECK(!bytes_append(b, 'x'));
    CHECK(!bytes_append(b, 'y'));
    CHECK_EQ(bytes_length(b), length);
    CHECK_EQ(bytes_capacity(b), capacity);
    CHECK_STR(stored(b), before);
    heap.grants = -1;
    CHECK(bytes_append(b, 'z'));
    CHECK_EQ(bytes_length(b), length + 1);
    bytes_free(b);
}
TEST(without_memory_there_is_no_array_and_nothing_is_lost)
{
    long before = heap.held;
    for (int granted = 0; granted < 3; granted++) {
        heap.grants = granted; /* so many requests succeed, the next one fails */
        struct bytes *b = bytes_new();
        if (granted == 0) CHECK(b == NULL);
        if (b) bytes_free(b);
        CHECK_EQ(heap.held, before);
    }
    heap.grants = -1;
    CHECK(bytes_new() != NULL);
}
TEST(free_releases_everything)
{
    long before = heap.held; struct bytes *b = bytes_new();
    for (int i = 0; i < 1000; i++) CHECK(bytes_append(b, 'x'));
    bytes_free(b);
    CHECK_EQ(heap.held, before);
}
TEST(the_program_also_reverses_the_byte_255)
{
    struct check_ran r = check_program("ab\377cd", 5);
    CHECK_EQ(r.size, 5);
    CHECK_MEM(r.out, "dc\377ba", 5);
}
