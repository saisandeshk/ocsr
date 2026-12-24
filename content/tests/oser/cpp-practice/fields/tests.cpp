#define main your_main
#include YOURS
#undef main
#include "check.h"

using row = std::vector<std::string_view>;

TEST(fields_stand_between_commas)
{
    CHECK_EQ(split("red,green,blue"), (row{ "red", "green", "blue" }));
}
TEST(a_record_without_a_comma_is_one_field)
{
    CHECK_EQ(split("red"), (row{ "red" }));
}
TEST(an_empty_field_is_kept)
{
    CHECK_EQ(split("a,,b"), (row{ "a", "", "b" }));
    CHECK_EQ(split(",a"), (row{ "", "a" }));
}
TEST(an_empty_last_field_is_kept)
{
    CHECK_EQ(split("a,,b,"), (row{ "a", "", "b", "" }));
    CHECK_EQ(split(",").size(), 2u);
}
TEST(an_empty_record_has_one_empty_field)
{
    CHECK_EQ(split("").size(), 1u);
    CHECK_EQ(split("")[0].size(), 0u);
}
TEST(the_fields_are_views_into_the_record)
{
    std::string record = "red,green"; row fields = split(record);
    CHECK_EQ(fields.size(), 2u);
    CHECK((const void *)fields[0].data() == record.data());
    CHECK((const void *)fields[1].data() == record.data() + 4);
    record[4] = 'G'; /* a view shows what the record holds now */
    CHECK_EQ(fields[1], "Green");
}
TEST(a_record_can_be_a_part_of_a_longer_text)
{
    std::string_view text = "one,two,three";
    CHECK_EQ(split(text.substr(0, 5)), (row{ "one", "t" }));
    CHECK_EQ(split(text.substr(4, 3)), (row{ "two" }));
}
TEST(a_hundred_thousand_fields)
{
    std::string record; for (int i = 0; i < 99999; i++) record += "x,";
    row fields = split(record);
    CHECK_EQ(fields.size(), 100000u);
    CHECK_EQ(fields[99998], "x");
    CHECK_EQ(fields[99999], "");
}
