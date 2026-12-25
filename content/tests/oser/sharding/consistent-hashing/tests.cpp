#define main your_main
#include YOURS
#undef main
#include "check.h"
#include <algorithm>
#include <map>

using Tokens = std::vector<std::pair<std::uint64_t, std::string>>;
static Ring ring(const Tokens &tokens) { Ring r; for (const auto &[position, shard] : tokens) CHECK(r.add(position, shard)); return r; }
/* The owners of some positions: "A A B". */
static std::string owners(const Ring &r, std::initializer_list<std::uint64_t> positions) { std::string s; for (auto p : positions) s += (s.empty() ? "" : " ") + r.owner(p); return s; }
/* The same numbers every time. */
static std::uint64_t dice() { static std::uint64_t x = 88172645463325252; x ^= x << 13; x ^= x >> 7; x ^= x << 17; return x; }
constexpr std::uint64_t LAST = UINT64_MAX;

TEST(a_position_belongs_to_the_next_token)
{
    CHECK_EQ(owners(ring({ { 20, "A" }, { 80, "B" } }), { 12, 35, 95 }), "A B A");
}
TEST(a_new_token_takes_only_what_lies_right_before_it)
{
    Ring before = ring({ { 20, "A" }, { 80, "B" } }), after = ring({ { 20, "A" }, { 80, "B" }, { 50, "C" } });
    CHECK_EQ(owners(after, { 12, 35, 95 }), "A C A");
    CHECK_EQ(owners(after, { 21, 50, 51, 80 }), "C C B B");
    CHECK_EQ(moved(before, after, { 12, 35, 95 }), 1u);
}
TEST(at_a_token_the_position_is_its_own)
{
    CHECK_EQ(owners(ring({ { 20, "A" }, { 80, "B" } }), { 20, 21, 80, 81 }), "A B B A");
}
TEST(behind_the_last_token_the_ring_starts_again)
{
    Ring r = ring({ { 1000, "A" }, { 2000, "B" } });
    CHECK_EQ(owners(r, { 2001, LAST, 0 }), "A A A");
    CHECK_EQ(owners(ring({ { 0, "A" }, { LAST, "B" } }), { 0, 1, LAST - 1, LAST }), "A B B B");
}
TEST(positions_use_all_64_bits)
{
    std::uint64_t half = std::uint64_t{ 1 } << 63;
    CHECK_EQ(owners(ring({ { 5, "A" }, { half + 5, "B" } }), { 5, 6, half - 1, half + 5, half + 6, LAST }), "A B B B A A");
}
TEST(two_tokens_cannot_have_one_position)
{
    Ring r = ring({ { 20, "A" }, { 80, "B" } });
    CHECK(!r.add(20, "C"));
    CHECK(!r.add(80, "B"));
    CHECK_EQ(owners(r, { 12, 35, 95 }), "A B A");
    CHECK(r.add(21, "C"));
}
TEST(a_shard_can_have_several_tokens)
{
    CHECK_EQ(owners(ring({ { 10, "A" }, { 20, "B" }, { 30, "A" }, { 40, "B" } }), { 5, 15, 25, 35, 45 }), "A B A B A");
}
TEST(the_order_of_adding_does_not_matter)
{
    Tokens tokens = { { 10, "A" }, { 20, "B" }, { 30, "C" }, { 40, "D" } };
    do CHECK_EQ(owners(ring(tokens), { 10, 11, 25, 31, 41 }), "A B C D A"); while (std::next_permutation(tokens.begin(), tokens.end()));
}
TEST(without_tokens_nobody_owns_anything)
{
    Ring empty;
    CHECK_EQ(empty.owner(7), "");
    CHECK_EQ(moved(empty, ring({ { 20, "A" } }), { 1, 2, 3 }), 3u);
}
/* Every answer is looked up a second time, token by token. */
TEST(many_tokens_and_positions_are_right)
{
    Ring r; std::map<std::uint64_t, std::string> all;
    for (int i = 0; i < 300; i++) { std::uint64_t at = dice(); std::string shard = std::to_string(i % 7); if (all.emplace(at, shard).second) CHECK(r.add(at, shard)); }
    for (int i = 0; i < 3000; i++) {
        std::uint64_t at = i % 5 ? dice() : std::next(all.begin(), i % 300)->first; std::string want;
        for (const auto &[token, shard] : all) if (token >= at) { want = shard; break; }
        CHECK_EQ(r.owner(at), want.empty() ? all.begin()->second : want);
    }
}
TEST(who_moves_goes_to_the_new_shard)
{
    Ring before, after; std::vector<std::uint64_t> keys; std::size_t to_new = 0;
    for (int i = 0; i < 200; i++) { std::uint64_t at = dice(); before.add(at, std::to_string(i % 10)); after.add(at, std::to_string(i % 10)); }
    for (int i = 0; i < 20; i++) after.add(dice(), "new");
    for (int i = 0; i < 5000; i++) keys.push_back(dice());
    for (auto key : keys) { if (after.owner(key) == "new") to_new++; else CHECK_EQ(after.owner(key), before.owner(key)); }
    CHECK(to_new > 0);
    CHECK_EQ(moved(before, after, keys), to_new);
    CHECK_EQ(moved(after, after, keys), 0u);
}
TEST(a_key_always_has_the_same_place)
{
    std::string a = "user:42", b = "user:"; b += "42";
    CHECK_EQ(place(a), place(b));
    CHECK_EQ(place(std::string_view("user:421").substr(0, 7)), place(a));
    CHECK(place("user:42") != place("user:43")); CHECK(place("ab") != place("ba")); CHECK(place("") != place("a"));
}
TEST(ten_thousand_keys_spread_over_the_whole_ring)
{
    int part[16] = {}, fewest = 10000;
    for (int i = 0; i < 10000; i++) part[place("key-" + std::to_string(i)) >> 60]++;
    for (int n : part) fewest = std::min(fewest, n);
    CHECK(fewest > 300); /* 625 would be even */
}
TEST_WITHIN(a_million_positions_are_found_quickly, 2)
{
    Ring r; std::size_t letters = 0;
    for (int i = 0; i < 10000; i++) r.add(dice(), "shard");
    for (int i = 0; i < 1000000; i++) letters += r.owner(dice()).size();
    CHECK_EQ(letters, 5000000u);
}
