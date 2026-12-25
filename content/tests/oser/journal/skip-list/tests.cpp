#define main your_main
#include YOURS
#undef main
#include "check.h"
#include "heap.h"
#include <map>

namespace tests { /* so that no name here gets in the way of yours */
static std::string shown(const std::vector<std::pair<std::string, std::uint64_t>> &all)
{
    std::string o; for (auto &[key, offset] : all) o += (o.empty() ? "" : " ") + key + "@" + std::to_string(offset); return o;
}
struct dice { unsigned seed; unsigned operator()(unsigned n) { seed = seed * 1103515245 + 12345; return (seed >> 16) % n; } };
static std::string name(unsigned n) { char text[16]; snprintf(text, sizeof text, "key%06u", n); return text; }
/* Puts n different keys in a mixed order and returns the comparisons that a lookup takes on average. */
static double cost(unsigned seed, int height, unsigned n)
{
    offsets list(seed, height); for (unsigned i = 0; i < n; i++) list.put(name(unsigned(i * 7919ull % n)), i);
    std::size_t before = list.comparisons(); for (unsigned i = 0; i < 1000; i++) CHECK(list.find(name(i * 31 % n)).has_value());
    return double(list.comparisons() - before) / 1000;
}

TEST(a_new_list_is_empty)
{
    offsets list(1); CHECK(!list.find("a")); CHECK(!list.find("")); CHECK_EQ(shown(list.scan("")), "");
}
TEST(a_key_is_found_with_its_offset)
{
    offsets list(1); list.put("red", 19); list.put("blue", 0);
    CHECK_EQ(list.find("red").value_or(1), 19u); CHECK_EQ(list.find("blue").value_or(1), 0u);
    CHECK(!list.find("green")); CHECK(!list.find("re")); CHECK(!list.find("redd"));
}
TEST(the_example_of_the_exercise)
{
    offsets list(1); list.put("c", 8); list.put("a", 16); list.put("b", 24); list.put("b", 32);
    CHECK_EQ(shown(list.scan("b")), "b@32 c@8"); CHECK(!list.find("d"));
}
TEST(a_key_that_is_put_again_is_there_once)
{
    offsets list(3); for (int i = 0; i < 50; i++) { list.put("a", std::uint64_t(i)); list.put("b", std::uint64_t(100 + i)); }
    CHECK_EQ(shown(list.scan("")), "a@49 b@149"); CHECK_EQ(list.find("a").value_or(0), 49u);
}
TEST(a_scan_begins_at_the_first_key_that_is_not_smaller)
{
    offsets list(1); for (const char *key : { "delta", "bravo", "echo", "alpha" }) list.put(key, 1);
    CHECK_EQ(shown(list.scan("bravo")), "bravo@1 delta@1 echo@1"); CHECK_EQ(shown(list.scan("c")), "delta@1 echo@1");
    CHECK_EQ(shown(list.scan("")), "alpha@1 bravo@1 delta@1 echo@1"); CHECK_EQ(shown(list.scan("f")), "");
}
TEST(keys_are_bytes_in_the_order_of_strings)
{
    offsets list(1); std::string zero("a\0b", 3); for (std::string key : { std::string("b"), std::string("ab"), std::string("\xff"), std::string("B"), std::string(""), zero, std::string("a") }) list.put(key, 1);
    std::vector<std::string> want{ "", "B", "a", zero, "ab", "b", "\xff" }, got; for (auto &[key, offset] : list.scan("")) got.push_back(key);
    CHECK(got == want); CHECK(list.find(zero).has_value()); CHECK(list.find("").has_value());
}
TEST(large_offsets_are_kept)
{
    offsets list(1); list.put("a", UINT64_MAX); list.put("b", 1ull << 32);
    CHECK_EQ(list.find("a").value_or(0), UINT64_MAX); CHECK_EQ(list.find("b").value_or(0), 1ull << 32);
}
TEST(the_callers_key_may_change_after_the_call)
{
    offsets list(1); std::string key = "a key that is too long to lie in the string itself";
    for (int i = 0; i < 5; i++) { key[0] = char('a' + i); list.put(key, std::uint64_t(i)); }
    key[0] = 'z'; for (int i = 0; i < 5; i++) { key[0] = char('a' + i); CHECK_EQ(list.find(key).value_or(99), std::uint64_t(i)); }
}
TEST(it_agrees_with_a_sorted_map)
{
    for (unsigned seed = 1; seed <= 8; seed++) for (int height : { 1, 2, 16 }) {
        offsets list(seed, height); std::map<std::string, std::uint64_t> map; dice roll{ seed * 77 };
        for (int i = 0; i < 400; i++) { std::string key = name(roll(150)); list.put(key, std::uint64_t(i)); map[key] = std::uint64_t(i); }
        for (unsigned k = 0; k < 150; k++) { auto want = map.find(name(k)); auto got = list.find(name(k)); CHECK_EQ(got.has_value(), want != map.end()); if (got) CHECK_EQ(*got, want->second); }
        for (unsigned from : { 0u, 1u, 74u, 149u, 150u }) CHECK(list.scan(name(from)) == decltype(list.scan(""))(map.lower_bound(name(from)), map.end()));
    }
}
TEST(rising_and_falling_keys)
{
    offsets up(1), down(1); std::string want;
    for (unsigned i = 0; i < 100; i++) { up.put(name(i), i); down.put(name(99 - i), 99 - i); want += (i ? " " : "") + name(i) + "@" + std::to_string(i); }
    CHECK_EQ(shown(up.scan("")), want); CHECK_EQ(shown(down.scan("")), want);
}
TEST(towers_make_a_lookup_short)
{
    for (unsigned seed : { 1u, 2u, 3u }) { double comparisons_of_a_lookup = cost(seed, 16, 10000); CHECK(comparisons_of_a_lookup > 5); CHECK(comparisons_of_a_lookup <= 100); }
}
TEST(without_towers_it_is_a_plain_list)
{
    double comparisons_of_a_lookup = cost(1, 1, 2000); CHECK(comparisons_of_a_lookup > 500);
}
TEST(the_same_seed_gives_the_same_towers)
{
    CHECK_EQ(cost(5, 16, 3000), cost(5, 16, 3000));
}
TEST(all_memory_goes_with_the_list)
{
    long before = heap.held;
    { offsets list(1); for (unsigned i = 0; i < 500; i++) list.put(name(i % 300) + " and more text than fits into a string", i); }
    CHECK_EQ(heap.held, before); heap_check();
}
TEST(a_long_list_goes_without_filling_the_stack)
{
    offsets list(1, 1); char key[16]; for (unsigned i = 400000; i > 0; i--) { snprintf(key, sizeof key, "%08u", i); list.put(key, i); }
    CHECK_EQ(list.find("00000001").value_or(0), 1u);
}
}
