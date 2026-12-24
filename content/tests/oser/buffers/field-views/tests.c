#include "check.h"
#include "heap.h"

struct view { const char *start; size_t length; };
struct view *split(const char *line, size_t length, size_t *count);

/* Splits a line and writes the lengths of its fields down: "3 0 4 0". */
static const char *lengths(const char *line, size_t length)
{
    static char text[4096]; size_t count = 0, at = 0; struct view *fields = split(line, length, &count);
    CHECK(fields != NULL); text[0] = 0;
    for (size_t i = 0; i < count && at < sizeof text - 32; i++) at += (size_t)sprintf(text + at, i ? " %zu" : "%zu", fields[i].length);
    free(fields); return text;
}

TEST(a_line_without_commas_is_one_field)
{
    size_t count = 0; const char *line = "red"; struct view *fields = split(line, 3, &count);
    CHECK(fields != NULL);
    CHECK_EQ(count, 1);
    CHECK_EQ(fields[0].start, line);
    CHECK_EQ(fields[0].length, 3);
    free(fields);
}
TEST(each_field_is_a_place_in_the_line_and_a_length)
{
    size_t count = 0; const char *line = "red,green,blue"; struct view *fields = split(line, 14, &count);
    CHECK_EQ(count, 3);
    CHECK_EQ(fields[0].start, line);     CHECK_EQ(fields[0].length, 3);
    CHECK_EQ(fields[1].start, line + 4);  CHECK_EQ(fields[1].length, 5);
    CHECK_EQ(fields[2].start, line + 10); CHECK_EQ(fields[2].length, 4);
    free(fields);
}
TEST(two_commas_in_a_row_hold_an_empty_field)
{
    CHECK_STR(lengths("a,,b", 4), "1 0 1");
    CHECK_STR(lengths("a,,,b", 5), "1 0 0 1");
}
TEST(a_comma_at_the_start_or_at_the_end_has_an_empty_field_beside_it)
{
    CHECK_STR(lengths(",red", 4), "0 3");
    CHECK_STR(lengths("red,", 4), "3 0");
    CHECK_STR(lengths(",", 1), "0 0");
}
TEST(an_empty_line_has_one_empty_field)
{
    CHECK_STR(lengths("", 0), "0");
}
TEST(what_follows_the_line_in_memory_is_not_looked_at)
{
    CHECK_STR(lengths("one,two,three", 5), "3 1"); /* the line is "one,t" */
    CHECK_STR(lengths("one,two", 3), "3");
    CHECK_STR(lengths(at_the_edge("a,bcd", 5), 5), "1 3"); /* the byte after it cannot be read */
    CHECK_STR(lengths(at_the_edge("abc,", 4), 4), "3 0");
}
TEST(a_zero_byte_does_not_end_a_field)
{
    CHECK_STR(lengths("a\0b,c", 5), "3 1");
}
TEST(the_line_is_not_changed)
{
    char line[] = "red,,blue,"; size_t count = 0; struct view *fields = split(line, 10, &count);
    CHECK_MEM(line, "red,,blue,", 11);
    CHECK_EQ(count, 4);
    line[6] = 'L'; /* a view shows the bytes of the line, whatever they are now */
    CHECK_MEM(fields[2].start, "bLue", 4);
    free(fields);
}
TEST(ten_thousand_fields)
{
    static char line[20000]; for (size_t i = 0; i < sizeof line; i++) line[i] = i % 2 ? ',' : 'x';
    size_t count = 0; struct view *fields = split(line, sizeof line, &count);
    CHECK_EQ(count, 10001);
    for (size_t i = 0; i < 10000; i++) { CHECK_EQ(fields[i].start, line + 2 * i); CHECK_EQ(fields[i].length, 1); }
    CHECK_EQ(fields[10000].length, 0);
    free(fields);
}
TEST(without_memory_there_are_no_views_and_nothing_is_lost)
{
    static char line[1000]; memset(line, ',', sizeof line); long before = heap.held; size_t count = 0; struct view *fields = NULL;
    for (int granted = 0; granted < 2000 && !fields; granted++) {
        heap.grants = granted; /* so many requests succeed, the next one fails */
        fields = split(line, sizeof line, &count);
        if (granted == 0) CHECK(fields == NULL);
        if (!fields) CHECK_EQ(heap.held, before);
    }
    CHECK_EQ(count, 1001);
    free(fields);
    CHECK_EQ(heap.held, before);
}
