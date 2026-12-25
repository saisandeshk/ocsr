#define main your_main
#include YOURS
#undef main
#include "check.h"
#include "heap.h"

namespace tests { /* so that no name here gets in the way of yours */
static std::string hex(const page &p)
{
    std::string all; char two[4]; for (unsigned byte : p) { snprintf(two, sizeof two, "%02x ", byte); all += two; }
    all.pop_back(); return all;
}
/* The records and the link that are found in these bytes: "1=20 257=7 -> 4". */
static std::string found(std::vector<std::uint8_t> bytes, std::size_t pages)
{
    auto *at = static_cast<const std::uint8_t *>(at_the_edge(bytes.data(), bytes.size())); /* reading further crashes */
    auto l = decode_leaf({ at, bytes.size() }, pages);
    if (!l) return "nothing";
    std::ostringstream o; for (record r : l->records) o << r.key << '=' << r.value << ' '; o << "-> " << l->next; return o.str();
}

TEST(two_records_in_the_last_leaf)
{
    CHECK_EQ(hex(encode_leaf({ { 1, 20 }, { 257, 7 } }, no_page)), "01 02 ff ff 01 00 14 00 01 01 07 00 00 00 00 00 00 00 00 00");
}
TEST(an_empty_leaf_and_a_full_one)
{
    CHECK_EQ(hex(encode_leaf({}, no_page)), "01 00 ff ff 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00");
    CHECK_EQ(hex(encode_leaf({ { 1, 2 }, { 3, 4 }, { 5, 6 }, { 7, 8 } }, 9)), "01 04 09 00 01 00 02 00 03 00 04 00 05 00 06 00 07 00 08 00");
}
TEST(the_low_byte_comes_first_in_every_field)
{
    CHECK_EQ(hex(encode_leaf({ { 0x1234, 0xabcd } }, 0x0102)), "01 01 02 01 34 12 cd ab 00 00 00 00 00 00 00 00 00 00 00 00");
}
TEST(a_leaf_is_read_back)
{
    CHECK_EQ(found({ 1, 2, 4, 0, 1, 0, 20, 0, 1, 1, 7, 0, 0, 0, 0, 0, 0, 0, 0, 0 }, 5), "1=20 257=7 -> 4");
    CHECK_EQ(found({ 1, 0, 255, 255, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 }, 1), "-> 65535");
    CHECK_EQ(found({ 1, 4, 255, 255, 1, 0, 2, 0, 3, 0, 4, 0, 5, 0, 6, 0, 7, 0, 8, 0 }, 1), "1=2 3=4 5=6 7=8 -> 65535");
}
TEST(keys_increase_as_numbers_not_as_bytes)
{
    CHECK_EQ(found({ 1, 3, 255, 255, 2, 0, 0, 0, 1, 1, 0, 0, 0, 2, 0, 0, 0, 0, 0, 0 }, 1), "2=0 257=0 512=0 -> 65535");
    CHECK_EQ(found({ 1, 2, 255, 255, 1, 1, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 }, 1), "nothing");
}
TEST(the_largest_key_is_a_key)
{
    CHECK_EQ(found({ 1, 2, 255, 255, 0, 0, 1, 0, 255, 255, 255, 255, 0, 0, 0, 0, 0, 0, 0, 0 }, 1), "0=1 65535=65535 -> 65535");
}
TEST(five_records_do_not_fit)
{
    CHECK_EQ(found({ 1, 5, 255, 255, 1, 0, 2, 0, 3, 0, 4, 0, 5, 0, 6, 0, 7, 0, 8, 0 }, 1), "nothing");
    CHECK_EQ(found({ 1, 255, 255, 255, 1, 0, 2, 0, 3, 0, 4, 0, 5, 0, 6, 0, 7, 0, 8, 0 }, 1), "nothing");
}
TEST(another_kind_is_no_leaf)
{
    for (std::uint8_t kind : { 0, 2, 3, 255 }) CHECK_EQ(found({ kind, 1, 255, 255, 1, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 }, 1), "nothing");
}
TEST(a_page_has_twenty_bytes)
{
    std::vector<std::uint8_t> bytes{ 1, 1, 255, 255, 1, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
    CHECK_EQ(found(bytes, 1), "1=2 -> 65535");
    for (std::size_t n : { 0, 1, 3, 8, 19, 21, 40 }) { bytes.resize(n); CHECK_EQ(found(bytes, 1), "nothing"); bytes = { 1, 1, 255, 255, 1, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 }; }
}
TEST(a_key_that_comes_twice_is_refused)
{
    CHECK_EQ(found({ 1, 2, 255, 255, 5, 0, 2, 0, 5, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0 }, 1), "nothing");
    CHECK_EQ(found({ 1, 4, 255, 255, 1, 0, 2, 0, 3, 0, 4, 0, 5, 0, 6, 0, 5, 0, 8, 0 }, 1), "nothing");
}
TEST(the_link_leads_to_a_page_that_exists)
{
    std::vector<std::uint8_t> bytes{ 1, 1, 6, 0, 1, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
    CHECK_EQ(found(bytes, 7), "1=2 -> 6"); CHECK_EQ(found(bytes, 6), "nothing"); CHECK_EQ(found(bytes, 5), "nothing");
}
TEST(what_was_encoded_is_decoded)
{
    page p = encode_leaf({ { 0, 65535 }, { 256, 1 }, { 65535, 0 } }, 300);
    CHECK_EQ(found({ p.begin(), p.end() }, 301), "0=65535 256=1 65535=0 -> 300");
}
}
