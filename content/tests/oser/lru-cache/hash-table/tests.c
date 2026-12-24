#include "check.h"

struct counts;
struct counts *counts_new(size_t buckets);
void counts_add(struct counts *t, const char *word);
int counts_get(const struct counts *t, const char *word);
void counts_each(const struct counts *t, void (*visit)(const char *word, int count, void *context), void *context);
void counts_free(struct counts *t);

TEST(a_word_is_counted_every_time)
{
    struct counts *t = counts_new(16);
    CHECK(t != NULL);
    counts_add(t, "pear"); counts_add(t, "plum"); counts_add(t, "pear");
    CHECK_EQ(counts_get(t, "pear"), 2);
    CHECK_EQ(counts_get(t, "plum"), 1);
    counts_free(t);
}
TEST(a_word_that_never_came_counts_nothing)
{
    struct counts *t = counts_new(4);
    CHECK_EQ(counts_get(t, "pear"), 0);
    counts_add(t, "pear");
    CHECK_EQ(counts_get(t, "pea"), 0);
    CHECK_EQ(counts_get(t, "pears"), 0);
    CHECK_EQ(counts_get(t, ""), 0);
    counts_free(t);
}
TEST(words_in_the_same_bucket_stay_apart)
{
    struct counts *t = counts_new(1); /* every word collides with every other */
    const char *words[] = { "ab", "ba", "abc", "cab", "a", "b" };
    for (int i = 0; i < 6; i++) for (int k = 0; k <= i; k++) counts_add(t, words[i]);
    for (int i = 0; i < 6; i++) CHECK_EQ(counts_get(t, words[i]), i + 1);
    counts_free(t);
}
TEST(the_table_keeps_a_copy_of_each_word)
{
    struct counts *t = counts_new(8); char buffer[16];
    strcpy(buffer, "first"); counts_add(t, buffer);
    strcpy(buffer, "second"); counts_add(t, buffer);
    strcpy(buffer, "xxxxxxxxxxx");
    CHECK_EQ(counts_get(t, "first"), 1);
    CHECK_EQ(counts_get(t, "second"), 1);
    CHECK_EQ(counts_get(t, "xxxxxxxxxxx"), 0);
    counts_free(t);
}

struct seen { int calls, sum, pears; };
static void look(const char *word, int count, void *context) { struct seen *s = context; s->calls++; s->sum += count; if (!strcmp(word, "pear")) s->pears += count; }
TEST(each_word_is_visited_once_with_the_callers_context)
{
    struct counts *t = counts_new(3); struct seen s = { 0, 0, 0 }, none = { 0, 0, 0 };
    counts_each(t, look, &none);
    CHECK_EQ(none.calls, 0);
    const char *words[] = { "pear", "plum", "fig", "pear", "kiwi", "pear" };
    for (int i = 0; i < 6; i++) counts_add(t, words[i]);
    counts_each(t, look, &s);
    CHECK_EQ(s.calls, 4);
    CHECK_EQ(s.sum, 6);
    CHECK_EQ(s.pears, 3);
    counts_free(t);
}
TEST(ten_thousand_words_in_a_few_buckets)
{
    struct counts *t = counts_new(64); char word[32];
    for (int round = 0; round < 2; round++) for (int i = 0; i < 10000; i++) { snprintf(word, sizeof word, "word%d", i); counts_add(t, word); }
    for (int i = 0; i < 10000; i += 997) { snprintf(word, sizeof word, "word%d", i); CHECK_EQ(counts_get(t, word), 2); }
    struct seen s = { 0, 0, 0 }; counts_each(t, look, &s);
    CHECK_EQ(s.calls, 10000);
    counts_free(t);
}
