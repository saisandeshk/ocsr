#define main your_main
#include YOURS
#undef main
#include "check.h"
#include "heap.h"
#include <algorithm>
#include <string>

/* The definition itself, without a table: slow, so only for short words. */
static std::size_t by_definition(std::string_view a, std::string_view b)
{
    if (a.empty() || b.empty()) return a.size() + b.size();
    if (a[0] == b[0]) return by_definition(a.substr(1), b.substr(1));
    return 1 + std::min({ by_definition(a.substr(1), b), by_definition(a, b.substr(1)), by_definition(a.substr(1), b.substr(1)) });
}

TEST(the_same_word_has_distance_0)
{
    CHECK_EQ(edit_distance("cat", "cat"), 0); CHECK_EQ(edit_distance("", ""), 0);
}
TEST(from_an_empty_word_every_letter_is_inserted)
{
    CHECK_EQ(edit_distance("", "cat"), 3); CHECK_EQ(edit_distance("cat", ""), 3);
}
TEST(one_letter_is_replaced)
{
    CHECK_EQ(edit_distance("cat", "cut"), 1); CHECK_EQ(edit_distance("cat", "bat"), 1); CHECK_EQ(edit_distance("cat", "cab"), 1);
}
TEST(one_letter_is_added_or_missing_anywhere)
{
    CHECK_EQ(edit_distance("cat", "cart"), 1); CHECK_EQ(edit_distance("cart", "cat"), 1);
    CHECK_EQ(edit_distance("cat", "cats"), 1); CHECK_EQ(edit_distance("cat", "at"), 1);
}
TEST(letters_that_only_move_over_do_not_count)
{
    CHECK_EQ(edit_distance("abcdef", "bcdefg"), 2);
    CHECK_EQ(edit_distance("kitten", "sitting"), 3);
}
TEST(two_letters_that_change_places_are_two_edits)
{
    CHECK_EQ(edit_distance("ab", "ba"), 2);
}
TEST(nothing_in_common)
{
    CHECK_EQ(edit_distance("cat", "dog"), 3); CHECK_EQ(edit_distance("a", "xyz"), 3);
}
TEST(all_short_words_agree_with_the_definition)
{
    std::vector<std::string> words{ "" };
    for (std::size_t i = 0; i < words.size() && words[i].size() < 4; i++) for (char c : { 'a', 'b', 'c' }) words.push_back(words[i] + c);
    for (auto &a : words) for (auto &b : words) if (edit_distance(a, b) != by_definition(a, b)) CHECK_EQ(a + " to " + b + ": " + std::to_string(edit_distance(a, b)), a + " to " + b + ": " + std::to_string(by_definition(a, b)));
}
TEST(words_of_64_letters)
{
    std::string a(64, 'x'), b(64, 'y'), c = a.substr(1) + "z";
    CHECK_EQ(edit_distance(a, b), 64); CHECK_EQ(edit_distance(a, c), 1); CHECK_EQ(edit_distance(a, "x"), 63);
}
TEST(only_the_view_counts_and_not_what_lies_behind_it)
{
    std::string_view word(static_cast<const char *>(at_the_edge("cat", 3)), 3);
    CHECK_EQ(edit_distance(word, "cart"), 1);
    CHECK_EQ(edit_distance(word.substr(0, 2), word), 1);
}
