#define main your_main
#include YOURS
#undef main
#include "check.h"
#include "heap.h"
#include <array>
#include <memory>
#include <string>
#include <string_view>
using namespace std::string_view_literals;

using payload = std::span<const std::byte>;
static payload bytes(std::string_view s) { return std::as_bytes(std::span(s)); }
static std::string text(payload p) { return std::string(reinterpret_cast<const char *>(p.data()), p.size()); }
/* Payloads of 2, 0 and 5 bytes, and then the same with a record that is cut off. */
static const std::string_view three = "\0\2Hi\0\0\0\5hello"sv, cut = "\0\2Hi\0\0\0\5hel"sv;

/* Counts in its own members. */
struct counter { int records = 0; std::size_t total = 0; void operator()(payload p) { records++; total += p.size(); } };
/* Whether visit_records takes such a visitor. */
template <class V> concept taken = requires(V v) { visit_records(payload(), v); };

TEST(a_template_visitor_counts)
{
    int records = 0; std::size_t total = 0;
    auto end = visit_records(bytes(three), [&](payload p) { records++; total += p.size(); });
    CHECK_EQ(records, 3);
    CHECK_EQ(total, 7);
    CHECK(!end);
}
TEST(an_erased_visitor_counts_the_same)
{
    int records = 0; std::size_t total = 0;
    record_parser parser([&](payload p) { records++; total += p.size(); });
    CHECK(!parser.parse(bytes(three)));
    CHECK_EQ(records, 3);
    CHECK_EQ(total, 7);
}
TEST(payloads_come_whole_and_in_order)
{
    std::string a, b;
    visit_records(bytes(three), [&](payload p) { a += "[" + text(p) + "]"; });
    record_parser([&](payload p) { b += "[" + text(p) + "]"; }).parse(bytes(three));
    CHECK_EQ(a, "[Hi][][hello]");
    CHECK_EQ(b, "[Hi][][hello]");
}
TEST(the_visitor_can_be_exchanged)
{
    int records = 0; std::size_t total = 0;
    record_parser parser([&](payload) { records++; });
    parser.parse(bytes(three));
    CHECK_EQ(records, 3);
    parser.set_visitor([&](payload p) { total += p.size(); });
    parser.parse(bytes(three));
    CHECK_EQ(records, 3);
    CHECK_EQ(total, 7);
}
TEST(the_visitor_itself_is_called_and_not_a_copy)
{
    counter c;
    visit_records(bytes(three), c);
    CHECK_EQ(c.records, 3);
    visit_records(bytes(three), c);
    CHECK_EQ(c.total, 14);
}
TEST(a_visitor_that_can_only_be_moved)
{
    auto sum = std::make_unique<std::size_t>(0); std::size_t *seen = sum.get(); std::size_t total = 0;
    visit_records(bytes(three), [sum = std::move(sum), &total](payload p) { *sum += p.size(); total = *sum; });
    CHECK_EQ(total, 7); (void)seen;
}
TEST(a_visitor_with_another_parameter_is_refused)
{
    auto of_int = [](int) {}; auto of_text = [](std::string_view) {}; auto of_two = [](payload, int) {};
    CHECK(!taken<decltype(of_int)>);
    CHECK(!taken<decltype(of_text)>);
    CHECK(!taken<decltype(of_two)>);
    CHECK(!taken<int>);
}
TEST(everything_that_can_be_called_with_a_payload_is_taken)
{
    auto plain = [](payload) {}; auto generic = [](auto p) { (void)p.size(); }; auto result = [](payload p) { return p.size(); };
    CHECK(taken<decltype(plain)> && taken<decltype(generic)> && taken<decltype(result)>);
    CHECK(taken<counter> && taken<void (*)(payload)> && taken<record_parser::visitor>);
}
TEST(both_stop_at_a_broken_record)
{
    counter c; auto a = visit_records(bytes(cut), c); int records = 0;
    auto b = record_parser([&](payload) { records++; }).parse(bytes(cut));
    CHECK_EQ(c.records, 2);
    CHECK_EQ(records, 2);
    CHECK(a && a->what == problem::short_body); CHECK_EQ(a->offset, 6);
    CHECK(b && b->what == problem::short_body); CHECK_EQ(b->offset, 6);
}
TEST(the_parser_keeps_a_visitor_that_captures_a_lot)
{
    long before = heap.held;
    {
        std::array<long, 100> many; many.fill(3); long sum = 0;
        record_parser parser([many, &sum](payload) { for (long x : many) sum += x; });
        parser.parse(bytes(three));
        CHECK_EQ(sum, 900);
        parser.set_visitor([many, &sum](payload p) { sum += many[p.size()]; });
        parser.parse(bytes(three));
        CHECK_EQ(sum, 909);
    }
    CHECK_EQ(heap.held, before);
}
TEST(an_empty_visitor_throws_when_a_record_comes)
{
    record_parser parser{ record_parser::visitor() }; bool threw = false;
    CHECK(!parser.parse(bytes("")));
    try { parser.parse(bytes(three)); } catch (const std::bad_function_call &) { threw = true; }
    CHECK(threw);
}
