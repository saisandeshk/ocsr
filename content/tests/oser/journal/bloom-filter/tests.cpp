#define main your_main
#include YOURS
#undef main
#include "check.h"
#include "heap.h"

namespace tests { /* so that no name here gets in the way of yours */
static std::vector<std::string> names(const char *what, int n)
{
    std::vector<std::string> all; for (int i = 0; i < n; i++) all.push_back(what + std::to_string(i)); return all;
}
/* How many of 10000 absent keys pass a filter of n keys. */
static int passing(int n, std::size_t bits, int positions)
{
    maybe filter(names("key", n), bits, positions); int pass = 0; for (auto &key : names("other", 10000)) pass += filter.has(key); return pass;
}

TEST(both_keys_pass_the_filter)
{
    maybe filter({ "red", "blue" }, 64, 3); CHECK(filter.has("red")); CHECK(filter.has("blue"));
}
TEST(a_large_filter_stops_an_absent_key)
{
    maybe filter({ "red", "blue" }, 100000, 4); int pass = 0; for (auto &key : names("green", 100)) pass += filter.has(key); CHECK(pass <= 2);
}
TEST(a_filter_of_one_bit_lets_every_key_pass)
{
    maybe filter({ "red", "blue" }, 1, 1); CHECK(filter.has("green")); CHECK(filter.has("red")); CHECK(filter.has(""));
}
TEST(no_key_of_the_filter_is_ever_stopped)
{
    for (std::size_t bits : { 1, 2, 7, 8, 9, 63, 64, 65, 1000, 4099 }) for (int positions : { 1, 2, 5, 16 }) {
        auto keys = names("key", 200); maybe filter(keys, bits, positions); int stopped = 0; for (auto &key : keys) stopped += !filter.has(key);
        CHECK_EQ(stopped, 0);
    }
    heap_check();
}
TEST(a_filter_without_keys_stops_everything)
{
    maybe filter({}, 1, 1); CHECK(!filter.has("red")); CHECK(!filter.has(""));
}
TEST(keys_are_bytes_of_any_value)
{
    std::vector<std::string> keys{ "", std::string("a\0b", 3), "\xff\x80\xc3" }; maybe filter(keys, 5000, 4); for (auto &key : keys) CHECK(filter.has(key));
    std::string more = "red and more"; maybe red({ "red" }, 5000, 4); CHECK(red.has(std::string_view(more).substr(0, 3)));
}
TEST(few_absent_keys_pass_with_sixteen_bits_for_each_key)
{
    int pass_of_10000 = passing(5000, 80000, 4); CHECK(pass_of_10000 <= 200);
    pass_of_10000 = passing(4096, 65536, 4); CHECK(pass_of_10000 <= 200);
}
TEST(a_larger_filter_lets_fewer_absent_keys_pass)
{
    int small = passing(5000, 10000, 2), large = passing(5000, 40000, 2); CHECK(small > large); CHECK(large > 0);
}
TEST(a_segment_finds_the_value_of_each_key)
{
    segment colors({ { "red", "1" }, { "blue", "" } }, 64, 3); CHECK_EQ(colors.find("red").value_or("absent"), "1"); CHECK_EQ(colors.find("blue").value_or("absent"), "");
}
TEST(a_key_that_only_passes_the_filter_is_absent)
{
    segment colors({ { "red", "1" }, { "blue", "2" } }, 1, 1); CHECK(!colors.find("green")); CHECK(!colors.find("re")); CHECK_EQ(colors.find("red").value_or("absent"), "1");
}
TEST(each_lookup_is_counted_once)
{
    segment colors({ { "red", "1" }, { "blue", "2" } }, 1, 1); for (const char *key : { "red", "green", "blue", "red", "white" }) colors.find(key);
    CHECK_EQ(colors.so_far().found, 3u); CHECK_EQ(colors.so_far().avoided, 0u); CHECK_EQ(colors.so_far().false_positives, 2u);
    segment none({}, 8, 1); none.find("red"); CHECK_EQ(none.so_far().found, 0u); CHECK_EQ(none.so_far().avoided, 1u); CHECK_EQ(none.so_far().false_positives, 0u);
}
TEST(a_large_filter_avoids_most_lookups_in_the_index)
{
    std::map<std::string, std::string> index; for (auto &key : names("key", 1000)) index[key] = "v" + key;
    segment large(index, 16000, 4); for (auto &key : names("other", 1000)) CHECK(!large.find(key)); for (auto &key : names("key", 1000)) CHECK_EQ(large.find(key).value_or("absent"), "v" + key);
    counts c = large.so_far(); CHECK_EQ(c.found, 1000u); CHECK_EQ(c.avoided + c.false_positives, 1000u); CHECK(c.avoided >= 970);
}
TEST(the_rate_is_a_share_of_the_absent_keys)
{
    CHECK_NEAR((counts{ .found = 90, .avoided = 6, .false_positives = 2 }.false_positive_rate()), 0.25, 1e-9);
    CHECK_NEAR((counts{ .found = 0, .avoided = 0, .false_positives = 5 }.false_positive_rate()), 1, 1e-9);
}
TEST(the_rate_is_zero_when_no_absent_key_was_looked_up)
{
    CHECK_EQ((counts{ .found = 3, .avoided = 0, .false_positives = 0 }.false_positive_rate()), 0.0); CHECK_EQ(counts{}.false_positive_rate(), 0.0);
}
}
