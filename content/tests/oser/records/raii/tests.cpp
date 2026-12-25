#define main your_main
#include YOURS
#undef main
#include "check.h"
#include <filesystem>
#include <fstream>

static const char *put(const char *path, std::string_view bytes) { std::ofstream(path, std::ios::binary) << bytes; return path; }
static bool is_open(int fd) { return fcntl(fd, F_GETFD) >= 0; }
static long open_files() { long n = 0; for (int fd = 0; fd < 1024; fd++) n += is_open(fd); return n; }
/* The number of the error that opening this path throws, or 0. */
static int error_of(const char *path)
{
    try { file f(path); return 0; } catch (const std::system_error &e) { return e.code().value(); }
}

TEST(the_size_of_a_file)
{
    CHECK_EQ(file(put("three", "red")).size(), 3);
    CHECK_EQ(file(put("lines", "a\nb\n")).size(), 4);
}
TEST(an_empty_file_has_no_bytes)
{
    CHECK_EQ(file(put("empty", "")).size(), 0);
}
TEST(the_file_can_be_read_while_the_object_lives)
{
    file f(put("three", "red")); char bytes[4] = "";
    CHECK_EQ(read(f.fd(), bytes, 3), 3);
    CHECK_STR(bytes, "red");
}
TEST(it_is_closed_when_the_object_goes)
{
    int fd;
    { file f(put("three", "red")); fd = f.fd(); CHECK(is_open(fd)); }
    CHECK(!is_open(fd));
}
TEST(it_is_closed_when_a_function_returns_early)
{
    int fd = -1; put("three", "red");
    auto early = [&](bool stop) { file f("three"); fd = f.fd(); if (stop) return 1; fd = -1; return 2; };
    CHECK_EQ(early(true), 1);
    CHECK(fd >= 0 && !is_open(fd));
}
TEST(it_is_closed_when_an_exception_passes)
{
    int fd = -1; put("three", "red");
    try { file f("three"); fd = f.fd(); throw 1; } catch (int) {}
    CHECK(fd >= 0 && !is_open(fd));
}
TEST(two_files_at_the_same_time)
{
    file a(put("three", "red"));
    { file b(put("four", "blue")); CHECK_EQ(b.size(), 4); }
    CHECK(is_open(a.fd()));
    CHECK_EQ(a.size(), 3);
}
TEST(a_missing_file_throws)
{
    CHECK_EQ(error_of("none"), ENOENT);
    put("three", "red");
    CHECK_EQ(error_of("three/more"), ENOTDIR);
}
TEST(a_folder_throws_and_nothing_stays_open)
{
    long before = open_files(); bool threw = false;
    try { file f("."); } catch (const std::runtime_error &) { threw = true; }
    CHECK(threw);
    CHECK_EQ(open_files(), before);
}
TEST(a_hundred_files_and_a_hundred_missing_ones)
{
    long before = open_files(); put("three", "red");
    for (int i = 0; i < 100; i++) {
        CHECK_EQ(file("three").size(), 3);
        CHECK_EQ(error_of("none"), ENOENT);
    }
    CHECK_EQ(open_files(), before);
}
TEST(descriptor_0_is_closed_like_any_other)
{
    put("three", "red"); close(0);
    { file f("three"); CHECK_EQ(f.fd(), 0); CHECK_EQ(f.size(), 3); }
    CHECK(!is_open(0));
}
TEST(it_cannot_be_copied_or_moved)
{
    CHECK(!std::is_copy_constructible_v<file>);
    CHECK(!std::is_copy_assignable_v<file>);
    CHECK(!std::is_move_constructible_v<file>);
    CHECK(!std::is_move_assignable_v<file>);
}
TEST(a_file_of_five_billion_bytes)
{
    put("large", ""); std::filesystem::resize_file("large", 5000000000);
    CHECK_EQ(file("large").size(), 5000000000);
}
