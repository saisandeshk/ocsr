#define main your_main
#include YOURS
#undef main
#include "check.h"

TEST(a_new_buffer_is_empty)
{
    text_buffer b;
    CHECK_EQ(b.text(), "");
    CHECK(!b.undo());
    CHECK_EQ(b.text(), "");
}
TEST(text_is_added_at_the_end)
{
    text_buffer b;
    b.append("red"); CHECK_EQ(b.text(), "red");
    b.append("fox"); CHECK_EQ(b.text(), "redfox");
}
TEST(undo_takes_back_the_last_append)
{
    text_buffer b; b.append("red"); b.append("fox");
    CHECK(b.undo());
    CHECK_EQ(b.text(), "red");
}
TEST(every_edit_can_be_undone_one_after_the_other)
{
    text_buffer b; b.append("a"); b.append("bcd"); b.append("ef");
    CHECK(b.undo()); CHECK_EQ(b.text(), "abcd");
    CHECK(b.undo()); CHECK_EQ(b.text(), "a");
    CHECK(b.undo()); CHECK_EQ(b.text(), "");
    CHECK(!b.undo());
    CHECK_EQ(b.text(), "");
}
TEST(after_an_undo_the_text_goes_on_from_there)
{
    text_buffer b; b.append("red"); b.append("fox"); b.undo(); b.append("cat");
    CHECK_EQ(b.text(), "redcat");
    CHECK(b.undo()); CHECK_EQ(b.text(), "red");
    CHECK(b.undo()); CHECK_EQ(b.text(), "");
}
TEST(appending_nothing_is_an_edit_as_well)
{
    text_buffer b; b.append("red"); b.append("");
    CHECK(b.undo()); CHECK_EQ(b.text(), "red");
    CHECK(b.undo()); CHECK_EQ(b.text(), "");
}
TEST(a_copy_has_the_text_and_the_history)
{
    text_buffer b; b.append("red"); b.append("fox"); text_buffer copy = b;
    CHECK_EQ(copy.text(), "redfox");
    CHECK(copy.undo()); CHECK_EQ(copy.text(), "red");
    CHECK(copy.undo()); CHECK_EQ(copy.text(), "");
    CHECK(!copy.undo());
}
TEST(editing_the_copy_leaves_the_original)
{
    text_buffer b; b.append("red"); text_buffer copy = b;
    copy.append("cat"); copy.append("!");
    CHECK_EQ(b.text(), "red");
    CHECK(copy.undo()); CHECK(copy.undo()); CHECK(copy.undo());
    CHECK(b.undo()); /* the original still has its own history */
    CHECK_EQ(b.text(), "");
}
TEST(editing_the_original_leaves_the_copy)
{
    text_buffer b; b.append("red"); text_buffer copy = b;
    b.append("fox"); b.undo(); b.undo(); b.append("blue");
    CHECK_EQ(copy.text(), "red");
    CHECK(copy.undo());
    CHECK_EQ(copy.text(), "");
    CHECK(!copy.undo());
}
TEST(assigning_replaces_text_and_history)
{
    text_buffer a, b; a.append("one"); a.append("two"); a.append("three"); b.append("red");
    a = b;
    CHECK_EQ(a.text(), "red");
    CHECK(a.undo()); CHECK(!a.undo());
    CHECK_EQ(b.text(), "red");
}
TEST(a_buffer_can_be_appended_to_itself)
{
    text_buffer b; b.append("ab"); b.append(b.text()); b.append(b.text());
    CHECK_EQ(b.text(), "abababab");
    b.undo(); CHECK_EQ(b.text(), "abab");
}
