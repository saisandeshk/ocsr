#define main your_main
#include YOURS
#undef main
#include "check.h"
#include "heap.h"
#include <fstream>
using namespace std::string_literals;
using namespace std::string_view_literals;

static const char *put(const char *path, std::string_view bytes) { std::ofstream(path, std::ios::binary) << bytes; return path; }
static std::span<const std::byte> as_bytes(std::string_view s) { return std::as_bytes(std::span(s)); }
static std::string text(std::span<const std::byte> b) { return std::string(reinterpret_cast<const char *>(b.data()), b.size()); }
static long open_files() { long n = 0; for (int fd = 0; fd < 1024; fd++) n += fcntl(fd, F_GETFD) >= 0; return n; }
static long mapped(std::string_view name) { long n = 0; std::ifstream maps("/proc/self/maps"); for (std::string l; std::getline(maps, l);) n += l.ends_with(name); return n; }
/* The payloads of a source and how it ended: "[Hi] [] end". */
static std::string all(const byte_source &from)
{
    std::string said;
    auto end = for_each_record(from, [&](std::span<const std::byte> payload) { said += "[" + text(payload) + "] "; });
    if (!end) return said + "end";
    return said + (end->what == problem::short_header ? "short header at " : end->what == problem::short_body ? "short body at " : "too long at ") + std::to_string(end->offset);
}
/* A source that the reader's code has never seen. */
static int alive;
struct our_source : byte_source {
    std::string kept; explicit our_source(std::string s) : kept(std::move(s)) { alive++; } ~our_source() { alive--; }
    std::span<const std::byte> bytes() const override { return as_bytes(kept); }
};

TEST(records_from_memory)
{
    CHECK_EQ(all(memory_source(as_bytes("\0\2Hi\0\0"sv))), "[Hi] [] end");
    CHECK_EQ(all(memory_source({})), "end");
}
TEST(records_from_a_file)
{
    CHECK_EQ(all(file_source(put("six", "\0\2Hi\0\0"sv))), "[Hi] [] end");
    CHECK_EQ(all(file_source(put("empty", ""))), "end");
}
TEST(the_source_is_chosen_while_the_program_runs)
{
    std::string_view six = "\0\2Hi\0\0"sv; put("six", six);
    for (bool file : { true, false }) {
        std::unique_ptr<byte_source> from; if (file) from = std::make_unique<file_source>("six"); else from = std::make_unique<memory_source>(as_bytes(six));
        CHECK_EQ(all(*from), "[Hi] [] end");
    }
}
TEST(any_other_source_works_too)
{
    CHECK_EQ(all(our_source("\0\3red\0\4blue"s)), "[red] [blue] end");
}
TEST(memory_is_borrowed_and_not_copied)
{
    std::string_view here = "\0\2Hi"sv; memory_source from(as_bytes(here));
    CHECK(from.bytes().data() == as_bytes(here).data());
    CHECK_EQ(from.bytes().size(), 4);
}
TEST(the_bytes_of_a_file_are_there_as_long_as_the_source)
{
    file_source from(put("six", "\0\2Hi\0\0"sv)); put("other", "something else"); file_source other("other");
    CHECK(text(from.bytes()) == "\0\2Hi\0\0"sv);
    CHECK_EQ(text(other.bytes()), "something else");
}
TEST(destroying_a_source_through_its_base_releases_everything)
{
    long before = open_files(), blocks = heap.held;
    { std::unique_ptr<byte_source> from = std::make_unique<file_source>(put("six.bin", "\0\2Hi\0\0"sv)); CHECK_EQ(from->bytes().size(), 6); }
    CHECK_EQ(mapped("six.bin"), 0);
    CHECK_EQ(open_files(), before);
    { std::unique_ptr<byte_source> from = std::make_unique<our_source>(std::string(100, 'x')); CHECK_EQ(alive, 1); }
    CHECK_EQ(alive, 0);
    CHECK_EQ(heap.held, blocks);
}
TEST(a_file_that_is_missing_throws)
{
    long before = open_files(); bool threw = false;
    try { file_source from("none"); } catch (const std::exception &) { threw = true; }
    CHECK(threw);
    CHECK_EQ(open_files(), before);
}
TEST(a_broken_record_is_not_visited)
{
    CHECK_EQ(all(memory_source(as_bytes("\0\2Hi\0\3ab"sv))), "[Hi] short body at 4");
    CHECK_EQ(all(memory_source(as_bytes("\0\2Hi\0"sv))), "[Hi] short header at 4");
    CHECK_EQ(all(memory_source(as_bytes("\x20\0"sv))), "too long at 0");
}
TEST(both_sources_fail_at_the_same_place)
{
    std::string_view cut = "\0\1x\0\5red"sv;
    CHECK_EQ(all(file_source(put("cut", cut))), "[x] short body at 3");
    CHECK_EQ(all(memory_source(as_bytes(cut))), "[x] short body at 3");
}
TEST(an_exception_of_the_visitor_reaches_the_caller)
{
    int visited = 0, caught = 0; our_source from("\0\1a\0\1b"s);
    try { for_each_record(from, [&](auto) { visited++; throw 7; }); } catch (int e) { caught = e; }
    CHECK_EQ(caught, 7);
    CHECK_EQ(visited, 1);
}
TEST(the_base_is_only_an_interface)
{
    CHECK(std::is_abstract_v<byte_source>);
    CHECK(std::has_virtual_destructor_v<byte_source>);
}
