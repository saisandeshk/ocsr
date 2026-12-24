#include "check.h"
#include "heap.h"

struct reader;
struct reader *reader_new(FILE *from);
int reader_next(struct reader *r, const char **line, size_t *length);
void reader_free(struct reader *r);

/* A stream with this text in it. */
static FILE *stream(const void *text, size_t size) { FILE *f = fmemopen((void *)text, size, "r"); CHECK(f != NULL); return f; }

static const char *line; static size_t length;
/* The next line is there, and it is this one. */
static void expect(struct reader *r, const char *want) { CHECK_EQ(reader_next(r, &line, &length), 1); CHECK_EQ(length, strlen(want)); CHECK_MEM(line, want, strlen(want)); }

TEST(a_line_comes_without_its_line_break)
{
    FILE *f = stream("red\nblue\n", 9); struct reader *r = reader_new(f);
    CHECK(r != NULL);
    expect(r, "red");
    expect(r, "blue");
    reader_free(r); fclose(f);
}
TEST(at_the_end_there_is_no_line_however_often_you_ask)
{
    FILE *f = stream("red\n", 4); struct reader *r = reader_new(f);
    expect(r, "red");
    CHECK_EQ(reader_next(r, &line, &length), 0);
    CHECK_EQ(reader_next(r, &line, &length), 0);
    reader_free(r); fclose(f);
}
TEST(an_empty_stream_has_no_lines)
{
    FILE *f = fopen("/dev/null", "r"); struct reader *r = reader_new(f);
    CHECK_EQ(reader_next(r, &line, &length), 0);
    reader_free(r); fclose(f);
}
TEST(an_empty_line_is_a_line)
{
    FILE *f = stream("\n\nred\n\n", 7); struct reader *r = reader_new(f);
    expect(r, ""); expect(r, ""); expect(r, "red"); expect(r, "");
    CHECK_EQ(reader_next(r, &line, &length), 0);
    reader_free(r); fclose(f);
}
TEST(the_last_line_needs_no_line_break)
{
    FILE *f = stream("red\nblue", 8); struct reader *r = reader_new(f);
    expect(r, "red"); expect(r, "blue");
    CHECK_EQ(reader_next(r, &line, &length), 0);
    reader_free(r); fclose(f);
}
TEST(a_short_line_after_a_long_one_is_short)
{
    FILE *f = stream("a line of some length\nab\n", 25); struct reader *r = reader_new(f);
    expect(r, "a line of some length"); expect(r, "ab");
    reader_free(r); fclose(f);
}
TEST(a_line_of_every_length_up_to_600_is_whole)
{
    static char text[200000], want[601]; size_t size = 0;
    for (size_t n = 0; n <= 600; n++) { for (size_t i = 0; i < n; i++) text[size++] = (char)('a' + (n + i) % 26); text[size++] = '\n'; }
    FILE *f = stream(text, size); struct reader *r = reader_new(f);
    for (size_t n = 0; n <= 600; n++) { for (size_t i = 0; i < n; i++) want[i] = (char)('a' + (n + i) % 26); want[n] = 0; expect(r, want); }
    reader_free(r); fclose(f);
}
TEST(a_line_of_a_million_bytes_is_whole)
{
    size_t size = 1000000; char *text = malloc(size + 1);
    for (size_t i = 0; i < size; i++) text[i] = (char)('a' + i % 23);
    text[size] = '\n'; FILE *f = stream(text, size + 1); struct reader *r = reader_new(f);
    CHECK_EQ(reader_next(r, &line, &length), 1);
    CHECK_EQ(length, size);
    CHECK_MEM(line, text, size);
    reader_free(r); fclose(f);
}
TEST(zero_bytes_and_the_byte_255_are_part_of_the_line)
{
    FILE *f = stream("a\0b\377c\nd", 7); struct reader *r = reader_new(f);
    CHECK_EQ(reader_next(r, &line, &length), 1);
    CHECK_EQ(length, 5);
    CHECK_MEM(line, "a\0b\377c", 5);
    expect(r, "d");
    reader_free(r); fclose(f);
}
TEST(two_readers_do_not_get_in_each_others_way)
{
    FILE *f = stream("one\ntwo\n", 8), *g = stream("red\nblue\n", 9); struct reader *r = reader_new(f), *s = reader_new(g); const char *kept;
    expect(r, "one"); kept = line; expect(s, "red");
    CHECK_MEM(kept, "one", 3);
    expect(r, "two"); expect(s, "blue");
    reader_free(r); reader_free(s); fclose(f); fclose(g);
}

/* Gives "ab", a line break and "cd", and after that fails, as a disk does. */
static ssize_t failing(void *cookie, char *to, size_t size) { int *calls = cookie; if (size < 5 || ++*calls > 1) { errno = EIO; return -1; } memcpy(to, "ab\ncd", 5); return 5; }
TEST(when_reading_fails_that_is_not_the_end)
{
    int calls = 0, status, lines = 0; FILE *f = fopencookie(&calls, "r", (cookie_io_functions_t){ .read = failing }); struct reader *r = reader_new(f);
    while ((status = reader_next(r, &line, &length)) == 1 && lines < 5) lines++;
    CHECK_EQ(status, -1);
    CHECK(lines <= 1); /* "cd" was cut short: it is not a line */
    reader_free(r); fclose(f);
}
TEST(when_memory_runs_out_the_part_that_was_read_is_there)
{
    static char text[3000004]; memcpy(text, "ab\n", 3); for (size_t i = 3; i < sizeof text; i++) text[i] = (char)('a' + i % 23);
    FILE *f = stream(text, sizeof text); struct reader *r = reader_new(f);
    expect(r, "ab");
    heap.grants = 0; /* from here on malloc and realloc return NULL */
    CHECK_EQ(reader_next(r, &line, &length), -1);
    heap.grants = -1;
    CHECK(length > 0); CHECK(length < sizeof text - 3);
    CHECK_MEM(line, text + 3, length);
    reader_free(r); fclose(f);
}
TEST(a_line_that_fits_takes_no_new_memory)
{
    static char text[5000]; memset(text, 'x', sizeof text); for (size_t i = 3000; i < sizeof text; i += 10) text[i] = '\n';
    FILE *f = stream(text, sizeof text); struct reader *r = reader_new(f);
    CHECK_EQ(reader_next(r, &line, &length), 1); CHECK_EQ(length, 3000);
    long taken = heap.taken; int lines = 1;
    while (reader_next(r, &line, &length) == 1) lines++;
    CHECK_EQ(lines, 201);
    CHECK_EQ(heap.taken, taken);
    reader_free(r); fclose(f);
}
TEST(free_releases_everything_but_the_stream)
{
    FILE *f = stream("a line that makes the buffer grow, if it began small\n", 53); setvbuf(f, NULL, _IONBF, 0);
    long before = heap.held; struct reader *r = reader_new(f);
    CHECK(r != NULL);
    CHECK_EQ(reader_next(r, &line, &length), 1);
    reader_free(r);
    CHECK_EQ(heap.held, before);
    CHECK_EQ(fclose(f), 0);
}
TEST(the_program_numbers_empty_lines_too)
{
    struct check_ran r = check_program("first\n\nlast", 11); const char *blank = strstr(r.out, "2 \n");
    if (blank) memmove(r.out + (blank - r.out) + 1, blank + 2, strlen(blank + 2) + 1); /* "2 " is as good as "2" */
    CHECK_STR(r.out, "1 first\n2\n3 last\n");
    CHECK_EQ(r.code, 0);
}
