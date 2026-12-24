#include "check.h"
#include "heap.h"

struct view { const char *start; size_t length; };
struct array;
struct array *array_new(size_t size);
bool array_append(struct array *a, const void *element);
bool array_get(const struct array *a, size_t at, void *element);
const void *array_data(const struct array *a);
size_t array_length(const struct array *a);
void array_clear(struct array *a);
void array_free(struct array *a);
struct reader;
struct reader *reader_new(FILE *from);
int reader_next(struct reader *r, struct view *line);
void reader_free(struct reader *r);
bool split(struct view line, struct array *fields);

struct pair { double x; char tag; }; /* 16 bytes, some of them padding */

TEST(an_array_holds_bytes)
{
    struct array *a = array_new(1); char c = 0;
    CHECK(a != NULL);
    CHECK_EQ(array_length(a), 0);
    CHECK(!array_get(a, 0, &c));
    for (const char *s = "bytes"; *s; s++) CHECK(array_append(a, s));
    CHECK_EQ(array_length(a), 5);
    CHECK(array_get(a, 1, &c)); CHECK_EQ(c, 'y');
    CHECK(!array_get(a, 5, &c));
    CHECK_MEM(array_data(a), "bytes", 5);
    array_free(a);
}
TEST(an_array_holds_larger_elements_whole)
{
    struct array *a = array_new(sizeof(struct pair)); struct pair p;
    for (int i = 0; i < 100; i++) { p = (struct pair){ i / 2.0, (char)i }; CHECK(array_append(a, &p)); }
    CHECK_EQ(array_length(a), 100);
    const struct pair *row = array_data(a);
    for (int i = 0; i < 100; i++) {
        CHECK(array_get(a, (size_t)i, &p));
        CHECK_EQ(p.x, i / 2.0); CHECK_EQ(p.tag, i);
        CHECK_EQ(row[i].x, i / 2.0);
    }
    array_free(a);
}
TEST(clearing_keeps_the_memory)
{
    struct array *a = array_new(sizeof(int)); int n = 7, got = 0;
    for (int i = 0; i < 50; i++) CHECK(array_append(a, &i));
    array_clear(a);
    CHECK_EQ(array_length(a), 0);
    CHECK(!array_get(a, 0, &got));
    long taken = heap.taken;
    for (int i = 0; i < 50; i++) CHECK(array_append(a, &n));
    CHECK_EQ(heap.taken, taken);
    CHECK(array_get(a, 49, &got)); CHECK_EQ(got, 7);
    array_free(a);
}
TEST(when_growing_is_refused_the_array_is_what_it_was)
{
    struct array *a = array_new(sizeof(int)); size_t length = 0; int got = 0;
    for (int i = 0; i < 10; i++) CHECK(array_append(a, &i));
    heap.grants = 0; /* from here on malloc and realloc return NULL */
    for (int i = 10; i < 100000 && array_append(a, &i); i++) {}
    length = array_length(a);
    CHECK(length >= 10); CHECK(length < 100000);
    for (size_t i = 0; i < length; i++) { CHECK(array_get(a, i, &got)); CHECK_EQ(got, (int)i); }
    heap.grants = -1; int next = (int)length;
    CHECK(array_append(a, &next));
    CHECK_EQ(array_length(a), length + 1);
    array_free(a);
}
TEST(a_size_that_does_not_fit_is_refused)
{
    static char element[1]; struct array *a = array_new(SIZE_MAX / 2 + 1); /* two of these are 0 bytes, if nobody looks */
    CHECK(a == NULL || !array_append(a, element));
    if (a) array_free(a);
}

static struct view text(const char *s) { return (struct view){ s, strlen(s) }; }
/* The fields as text, in brackets: "[red][][blue]". */
static const char *fields(const struct array *a)
{
    static char all[1024]; size_t at = 0; struct view v; all[0] = 0;
    for (size_t i = 0; i < array_length(a) && at < 900; i++) { CHECK(array_get(a, i, &v)); at += (size_t)snprintf(all + at, sizeof all - at, "[%.*s]", (int)v.length, v.start); }
    return all;
}
TEST(split_fills_an_array_with_views)
{
    struct array *a = array_new(sizeof(struct view)); struct view line = text("red,,blue,"), v;
    CHECK(split(line, a));
    CHECK_STR(fields(a), "[red][][blue][]");
    CHECK(array_get(a, 2, &v)); CHECK_EQ(v.start, line.start + 5);
    array_free(a);
}
TEST(split_begins_anew_for_every_line)
{
    struct array *a = array_new(sizeof(struct view));
    CHECK(split(text("a,b,c"), a));
    CHECK(split(text("one"), a));
    CHECK_STR(fields(a), "[one]");
    CHECK(split(text(""), a));
    CHECK_STR(fields(a), "[]");
    array_free(a);
}
TEST(a_run_of_commas_is_a_run_of_empty_fields)
{
    struct array *a = array_new(sizeof(struct view));
    CHECK(split(text("a,,,,b,,"), a));
    CHECK_STR(fields(a), "[a][][][][b][][]");
    array_free(a);
}
TEST(the_reader_gives_line_after_line)
{
    char lines[] = "short\n\na much longer line than the one before\nend"; FILE *f = fmemopen(lines, strlen(lines), "r"); struct reader *r = reader_new(f); struct view v;
    CHECK(r != NULL);
    CHECK_EQ(reader_next(r, &v), 1); CHECK_EQ(v.length, 5);  CHECK_MEM(v.start, "short", 5);
    CHECK_EQ(reader_next(r, &v), 1); CHECK_EQ(v.length, 0);
    CHECK_EQ(reader_next(r, &v), 1); CHECK_EQ(v.length, 38); CHECK_MEM(v.start, "a much longer line than the one before", 38);
    CHECK_EQ(reader_next(r, &v), 1); CHECK_EQ(v.length, 3);  CHECK_MEM(v.start, "end", 3);
    CHECK_EQ(reader_next(r, &v), 0);
    reader_free(r); fclose(f);
}
TEST(free_releases_everything)
{
    FILE *f = fmemopen("red,green\n", 10, "r"); setvbuf(f, NULL, _IONBF, 0); long before = heap.held;
    struct reader *r = reader_new(f); struct array *a = array_new(sizeof(struct view)); struct view v;
    CHECK_EQ(reader_next(r, &v), 1);
    CHECK(split(v, a));
    array_free(a); reader_free(r);
    CHECK_EQ(heap.held, before);
    fclose(f);
}
