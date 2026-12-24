#define main your_main
#include YOURS
#undef main
#include "check.h"

/* The records as text: "Ana 8, Ben 8". */
static std::string listed(const std::vector<record> &records)
{
    std::string text; for (const record &r : records) text += (text.empty() ? "" : ", ") + r.name + " " + std::to_string(r.score); return text;
}

TEST(the_higher_score_stands_before)
{
    CHECK(before({ "Zoe", 9 }, { "Ana", 2 }));
    CHECK(!before({ "Ana", 2 }, { "Zoe", 9 }));
    CHECK(before({ "Ana", -1 }, { "Ana", -2 }));
}
TEST(with_equal_scores_the_smaller_name_stands_before)
{
    CHECK(before({ "Ana", 8 }, { "Ben", 8 }));
    CHECK(!before({ "Ben", 8 }, { "Ana", 8 }));
}
TEST(a_record_does_not_stand_before_itself)
{
    record ana{ "Ana", 8 }, other{ "Ana", 8 };
    CHECK(!before(ana, ana));
    CHECK(!before(ana, other)); CHECK(!before(other, ana));
}
TEST(before_holds_for_the_largest_scores_too)
{
    CHECK(before({ "Ana", INT32_MAX }, { "Ben", INT32_MIN }));
    CHECK(!before({ "Ben", INT32_MIN }, { "Ana", INT32_MAX }));
}
TEST(three_records_are_put_in_order)
{
    CHECK_EQ(listed(top_three({ { "Cleo", 5 }, { "Ben", 8 }, { "Ana", 8 } })), "Ana 8, Ben 8, Cleo 5");
}
TEST(of_many_only_the_best_three_are_left)
{
    CHECK_EQ(listed(top_three({ { "Dan", 1 }, { "Cleo", 5 }, { "Eve", 7 }, { "Ben", 8 }, { "Fay", 6 } })), "Ben 8, Eve 7, Fay 6");
}
TEST(fewer_than_three_are_all_there)
{
    CHECK_EQ(listed(top_three({ { "Ben", 3 }, { "Ana", 4 } })), "Ana 4, Ben 3");
    CHECK_EQ(listed(top_three({ { "Ana", 4 } })), "Ana 4");
    CHECK_EQ(listed(top_three({})), "");
}
TEST(identical_records_both_count)
{
    CHECK_EQ(listed(top_three({ { "Ana", 4 }, { "Ben", 5 }, { "Ana", 4 }, { "Cleo", 1 } })), "Ben 5, Ana 4, Ana 4");
}
TEST(a_thousand_equal_records_are_sorted_safely)
{
    CHECK_EQ(listed(top_three(std::vector<record>(1000, record{ "Ana", 4 }))), "Ana 4, Ana 4, Ana 4");
}
