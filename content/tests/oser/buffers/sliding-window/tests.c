#include "check.h"
#include "heap.h"

bool span(const char *line, size_t length, size_t width, char delimiter, size_t *start, size_t *count);

/* The answer as text: "0 2", or "-" when there is none. */
static const char *best(const char *line, size_t length, size_t width, char delimiter)
{
    static char text[64]; size_t start = 0, count = 0;
    if (!span(line, length, width, delimiter, &start, &count)) return "-";
    snprintf(text, sizeof text, "%zu %zu", start, count); return text;
}

TEST(the_example)
{
    CHECK_STR(best("a,,b,c", 6, 3, ','), "0 2");
}
TEST(the_best_span_can_be_in_the_middle)
{
    CHECK_STR(best("abc,,,def", 9, 3, ','), "3 3");
}
TEST(the_best_span_can_be_the_last_one)
{
    CHECK_STR(best("a,bcd,,", 7, 2, ','), "5 2");
    CHECK_STR(best("ab,", 3, 1, ','), "2 1");
}
TEST(of_equal_spans_the_first_one_counts)
{
    CHECK_STR(best(",a,a,a", 6, 2, ','), "0 1");
    CHECK_STR(best("aa,,aa,,", 8, 2, ','), "2 2");
}
TEST(without_any_delimiter_it_is_the_first_span_with_none)
{
    CHECK_STR(best("abcdef", 6, 4, ','), "0 0");
}
TEST(a_span_as_wide_as_the_line)
{
    CHECK_STR(best(",a,b,", 5, 5, ','), "0 3");
}
TEST(a_line_shorter_than_the_width_has_no_span)
{
    CHECK_STR(best("ab", 2, 3, ','), "-");
    CHECK_STR(best("", 0, 1, ','), "-");
    CHECK_STR(best(",,", 2, SIZE_MAX, ','), "-");
}
TEST(a_width_of_zero_has_no_span)
{
    CHECK_STR(best(",,", 2, 0, ','), "-");
    CHECK_STR(best("", 0, 0, ','), "-");
}
TEST(any_byte_can_be_the_delimiter)
{
    CHECK_STR(best("a b  c", 6, 2, ' '), "3 2");
    CHECK_STR(best("a\0b\0\0c", 6, 2, '\0'), "3 2");
    CHECK_STR(best("a,\377\377,", 5, 2, '\377'), "2 2");
}
TEST(nothing_outside_the_line_is_looked_at)
{
    CHECK_STR(best("a,b,,,", 3, 2, ','), "0 1"); /* the line is "a,b" */
    const char *line = at_the_edge("ab,,c,", 6);  /* the byte after it cannot be read */
    CHECK_STR(best(line, 6, 2, ','), "2 2");
    CHECK_STR(best(line, 6, 6, ','), "0 3");
}
TEST(it_agrees_with_counting_every_span_anew)
{
    unsigned random = 1; char line[24];
    for (int round = 0; round < 3000; round++) {
        size_t length = (random = random * 1103515245 + 12345) / 65536 % sizeof line, width = 1 + (random = random * 1103515245 + 12345) / 65536 % 8, start = 0, most = 0;
        for (size_t i = 0; i < length; i++) line[i] = (random = random * 1103515245 + 12345) / 65536 % 3 ? 'x' : ',';
        for (size_t s = 0; s + width <= length; s++) { size_t n = 0; for (size_t i = s; i < s + width; i++) n += line[i] == ','; if (n > most) { most = n; start = s; } }
        char want[64]; snprintf(want, sizeof want, width <= length ? "%zu %zu" : "-", start, most);
        CHECK_STR(best(line, length, width, ','), want);
    }
}
TEST_WITHIN(a_wide_span_over_a_long_line_is_quick, 2)
{
    size_t length = 2000000, start = 0, count = 0; char *line = malloc(length);
    for (size_t i = 0; i < length; i++) line[i] = i % 3 == 0 || (i > 900000 && i < 900100) ? ',' : 'x';
    long taken = heap.taken;
    CHECK(span(line, length, 1000000, ',', &start, &count));
    CHECK_EQ(heap.taken, taken); /* two positions and a count are enough */
    CHECK_EQ(start, 0);
    CHECK_EQ(count, 333334 + 66);
    free(line);
}
