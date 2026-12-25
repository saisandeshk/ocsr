#define main your_main
#include YOURS
#undef main
#include "check.h"
#include "heap.h"
#include <filesystem>
#include <fstream>
using namespace std::string_view_literals;

static const char *put(const char *path, std::string_view bytes) { std::ofstream(path, std::ios::binary) << bytes; return path; }
static std::string text(const mapping &m) { return std::string(reinterpret_cast<const char *>(m.bytes().data()), m.bytes().size()); }
/* What the process holds of files: open descriptors, and mapped pieces of the files with this name. */
static long open_files() { long n = 0; for (int fd = 0; fd < 1024; fd++) n += fcntl(fd, F_GETFD) >= 0; return n; }
static long mapped(std::string_view name) { long n = 0; std::ifstream maps("/proc/self/maps"); for (std::string l; std::getline(maps, l);) n += l.ends_with(name); return n; }
static bool throws(const char *path) { try { mapping m(path); return false; } catch (const std::runtime_error &) { return true; } }

/* A mapping that can be moved has to be moved well. */
template <class M> void move_it()
{
    if constexpr (std::is_move_constructible_v<M>) {
        { M a(put("colors.txt", "red")), b = std::move(a); CHECK_EQ(text(b), "red"); CHECK_EQ(mapped("colors.txt"), 1); }
        CHECK_EQ(mapped("colors.txt"), 0);
    }
}

TEST(a_mapping_has_the_bytes_of_the_file)
{
    mapping m(put("colors", "red\nblue"));
    CHECK_EQ(m.bytes().size(), 8);
    CHECK_EQ(text(m), "red\nblue");
}
TEST(an_empty_file_is_a_mapping_of_no_bytes)
{
    mapping m(put("empty", ""));
    CHECK_EQ(m.bytes().size(), 0);
}
TEST(zero_bytes_belong_to_the_file)
{
    mapping m(put("zeros", "a\0b\0"sv));
    CHECK_EQ(m.bytes().size(), 4);
    CHECK(text(m) == "a\0b\0"sv);
}
TEST(two_mappings_at_the_same_time)
{
    mapping a(put("one", "red")); { mapping b(put("two", "blue")); CHECK_EQ(text(b), "blue"); }
    CHECK_EQ(text(a), "red");
}
TEST(nothing_stays_behind)
{
    long before = open_files(); put("colors.txt", "red\nblue"); put("empty", "");
    for (int i = 0; i < 100; i++) { mapping m("colors.txt"), none("empty"); CHECK_EQ(m.bytes().size(), 8); }
    CHECK_EQ(mapped("colors.txt"), 0);
    CHECK_EQ(open_files(), before);
}
TEST(a_missing_file_throws)
{
    long before = open_files();
    CHECK(throws("none"));
    CHECK_EQ(open_files(), before);
}
TEST(a_file_that_opens_but_cannot_be_mapped_leaves_no_descriptor)
{
    long before = open_files();
    CHECK(throws(".")); /* a folder can be opened */
    CHECK_EQ(open_files(), before);
}
TEST(it_is_not_copied)
{
    CHECK(!std::is_copy_constructible_v<mapping> && !std::is_copy_assignable_v<mapping>);
    move_it<mapping>();
}
TEST(the_first_line)
{
    CHECK_EQ(first_line("red\nblue\n"), "red");
    CHECK_EQ(first_line("red\n"), "red");
    CHECK_EQ(first_line("\nred"), "");
}
TEST(a_line_can_end_where_the_text_ends)
{
    CHECK_EQ(first_line("red"), "red");
    CHECK_EQ(first_line(""), "");
}
TEST(the_line_is_a_view_and_not_a_copy)
{
    std::string_view all = "red\nblue";
    CHECK(first_line(all).data() == all.data());
}
TEST(a_zero_byte_does_not_end_a_line)
{
    CHECK(first_line("a\0b\nc"sv) == "a\0b"sv);
}
TEST(nothing_behind_the_text_is_read)
{
    std::string_view all(static_cast<const char *>(at_the_edge("blue", 4)), 4);
    CHECK_EQ(first_line(all), "blue");
    CHECK_EQ(first_line(all.substr(4)), "");
}
