#define main your_main
#include YOURS
#undef main
#include "check.h"
#include "heap.h"
#include <array>
using namespace std::string_literals;
using namespace std::string_view_literals;

static std::span<const std::byte> bytes(std::string_view s) { return std::as_bytes(std::span(s)); }
/* What a reader says next, as text: "[Hi]", "end", "short body at 4". */
static std::string shown(record_reader &r)
{
    outcome o = r.next();
    if (auto *x = std::get_if<record>(&o)) return "[" + std::string(reinterpret_cast<const char *>(x->payload.data()), x->payload.size()) + "]";
    if (auto *f = std::get_if<failure>(&o)) return (f->what == problem::short_header ? "short header at " : f->what == problem::short_body ? "short body at " : "too long at ") + std::to_string(f->offset);
    return "end";
}
/* Everything until the end or a failure. The input ends where memory ends. */
static std::string all(std::string_view input)
{
    record_reader r({ static_cast<const std::byte *>(at_the_edge(input.data(), input.size())), input.size() });
    std::string said; for (int i = 0; i < 100; i++) { std::string s = shown(r); said += s; if (s[0] != '[') break; said += " "; }
    return said;
}
/* A record of n bytes. */
static std::string of_size(std::size_t n) { return std::string{ static_cast<char>(n >> 8), static_cast<char>(n) } + std::string(n, 'x'); }

constexpr std::array four{ std::byte{ 0x12 }, std::byte{ 0x34 }, std::byte{ 0xab }, std::byte{ 0xcd } };
template <class T> concept readable = requires { read_big<T>(std::span<const std::byte>(four)); };
template <class T> concept at_compile_time = requires { typename std::bool_constant<read_big<T>(std::span<const std::byte>(four)) != 0>; };

TEST(the_high_byte_comes_first)
{
    CHECK_EQ(read_big<std::uint16_t>(bytes("\x01\x02")), 0x0102);
    CHECK_EQ(read_big<std::uint16_t>(four), 0x1234);
    CHECK_EQ(read_big<std::uint32_t>(four), 0x1234abcdu);
}
TEST(bytes_above_127_are_not_negative)
{
    CHECK_EQ(read_big<std::uint16_t>(bytes("\x00\xff"sv)), 255);
    CHECK_EQ(read_big<std::uint32_t>(bytes("\xff\xfe\xfd\xfc")), 0xfffefdfcu);
}
TEST(a_number_is_known_at_compile_time)
{
    CHECK(at_compile_time<std::uint16_t>);
    CHECK(at_compile_time<std::uint32_t>);
}
TEST(only_unsigned_widths_are_accepted)
{
    CHECK(readable<std::uint16_t> && readable<std::uint32_t>);
    CHECK(!readable<std::int16_t> && !readable<int>);
    CHECK(!readable<float> && !readable<double>);
    CHECK(!readable<bool>);
}
TEST(two_records_and_the_end)
{
    CHECK_EQ(all("\0\2Hi\0\0"sv), "[Hi] [] end");
}
TEST(no_input_is_a_clean_end)
{
    CHECK_EQ(all(""), "end");
}
TEST(an_empty_record_is_not_the_end)
{
    CHECK_EQ(all("\0\0\0\1x"sv), "[] [x] end");
}
TEST(one_byte_is_no_header)
{
    CHECK_EQ(all("\0\2Hi\0\0\0"sv), "[Hi] [] short header at 6");
    CHECK_EQ(all("\0"sv), "short header at 0");
}
TEST(a_payload_that_ends_too_early)
{
    CHECK_EQ(all("\0\2Hi\0\3ab"sv), "[Hi] short body at 4");
    CHECK_EQ(all("\0\1"sv), "short body at 0");
}
TEST(the_longest_record)
{
    CHECK_EQ(all(of_size(4096)), "[" + std::string(4096, 'x') + "] end");
    CHECK_EQ(all(of_size(300) + of_size(1)), "[" + std::string(300, 'x') + "] [x] end");
}
TEST(a_length_over_the_limit)
{
    CHECK_EQ(all("\0\1x"s + of_size(4097)), "[x] too long at 3");
    CHECK_EQ(all("\xff\xff"), "too long at 0");
}
TEST(the_end_and_a_failure_stay)
{
    record_reader good(bytes("\0\1x"sv)), bad(bytes("\0\1x\0\5y"sv));
    CHECK_EQ(shown(good), "[x]"); CHECK_EQ(shown(good), "end"); CHECK_EQ(shown(good), "end");
    CHECK_EQ(shown(bad), "[x]"); CHECK_EQ(shown(bad), "short body at 3"); CHECK_EQ(shown(bad), "short body at 3");
}
TEST(a_payload_is_a_view_into_the_input)
{
    std::string_view input = "\0\2Hi"sv; record_reader r(bytes(input)); outcome o = r.next();
    CHECK(std::holds_alternative<record>(o));
    CHECK(reinterpret_cast<const char *>(std::get<record>(o).payload.data()) == input.data() + 2);
}
TEST(text_can_hold_a_zero_byte)
{
    CHECK_EQ(as_text(bytes("a\0b"sv)).size(), 3);
    CHECK(as_text(bytes("a\0b"sv)) == "a\0b"sv);
    CHECK_EQ(as_text({}), "");
}
