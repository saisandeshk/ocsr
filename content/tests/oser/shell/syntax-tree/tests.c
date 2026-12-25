#include "check.h"

/* The words `word` and then `end`, this many times each, as one line. */
static char *line(const char *word, const char *end, int times)
{
    char *s = malloc(times * (strlen(word) + strlen(end)) + 2), *at = s;
    for (int i = 0; i < times; i++) at = stpcpy(at, word);
    for (int i = 0; i < times; i++) at = stpcpy(at, end);
    strcpy(at, "\n"); return s;
}

TEST(a_line_that_is_too_long_is_not_cut_short)
{
    char *in = line("x ", "| ", 40000); /* one operator too many, at the very end */
    struct check_ran r = check_program(in, strlen(in));
    CHECK_EQ(r.code, 0);
    CHECK_STR(r.out, "error\n");
}
TEST(ten_thousand_wrong_lines_leave_nothing_behind)
{
    const char *bad = "a b c d e f | |\n"; size_t n = strlen(bad); char *in = malloc(10000 * n + 10);
    for (int i = 0; i < 10000; i++) memcpy(in + i * n, bad, n);
    strcpy(in + 10000 * n, "a b |\n");
    struct check_ran r = check_program(in, strlen(in));
    CHECK_EQ(r.code, 0);
    CHECK_EQ(r.size, 10000 * strlen("error\n") + strlen("(a | b)\n"));
    CHECK_STR(r.out + 10000 * strlen("error\n"), "(a | b)\n");
}
