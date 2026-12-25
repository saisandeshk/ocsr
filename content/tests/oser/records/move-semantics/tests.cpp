#define main your_main
#include YOURS
#undef main
#include "check.h"
#include "heap.h"
#include <fstream>
#include <functional>
#include <thread>
#include <vector>

static bool is_open(int fd) { return fcntl(fd, F_GETFD) >= 0; }
static int some_fd() { return open("/dev/null", O_RDONLY); }
static buffer filled(std::string_view s) { buffer b(s.size()); memcpy(b.data(), s.data(), s.size()); return b; }
static std::string text(buffer &b) { return std::string(reinterpret_cast<char *>(b.data()), b.size()); }

TEST(a_new_buffer_has_so_many_bytes)
{
    buffer none, five(5);
    CHECK_EQ(none.size(), 0);
    CHECK_EQ(five.size(), 5);
    memcpy(five.data(), "12345", 5);
    CHECK_EQ(text(five), "12345");
}
TEST(moving_hands_over_the_same_bytes)
{
    buffer a = filled("abc"); std::byte *before = a.data();
    buffer b = std::move(a);
    CHECK_EQ(b.size(), 3);
    CHECK_EQ(text(b), "abc");
    CHECK(b.data() == before);
}
TEST(a_buffer_that_was_moved_from_has_nothing)
{
    buffer a = filled("abc"), b = std::move(a);
    CHECK(a.data() == nullptr);
    CHECK_EQ(a.size(), 0);
    a = filled("again");
    CHECK_EQ(text(a), "again");
    CHECK_EQ(text(b), "abc");
}
TEST(moving_into_a_full_buffer_releases_what_it_had)
{
    long before = heap.held;
    {
        buffer a = filled("abc"), b = filled("something longer"); std::byte *there = a.data(); long two = heap.held;
        b = std::move(a);
        CHECK_EQ(heap.held, two - 1);
        CHECK_EQ(text(b), "abc");
        CHECK(b.data() == there);
        CHECK_EQ(a.size(), 0);
        CHECK(a.data() == nullptr);
    }
    CHECK_EQ(heap.held, before);
}
TEST(all_memory_is_released_once)
{
    long before = heap.held;
    {
        buffer a = filled("abc"), b = std::move(a), c; c = std::move(b);
        std::vector<buffer> many; for (int i = 0; i < 20; i++) many.push_back(filled("many"));
        for (auto &m : many) CHECK_EQ(text(m), "many");
    }
    CHECK_EQ(heap.held, before);
    heap_check();
}
TEST(a_buffer_moved_into_itself_stays)
{
    buffer a = filled("abc"); buffer &same = a;
    a = std::move(same);
    CHECK_EQ(a.size(), 3);
    CHECK_EQ(text(a), "abc");
}
TEST(a_descriptor_is_closed_by_its_owner)
{
    int fd = some_fd();
    { descriptor d(fd); CHECK_EQ(d.get(), fd); CHECK(is_open(fd)); }
    CHECK(!is_open(fd));
    descriptor none; CHECK_EQ(none.get(), -1);
}
TEST(a_descriptor_that_was_moved_belongs_to_the_new_owner)
{
    int fd = some_fd(); descriptor a(fd);
    {
        descriptor b = std::move(a);
        CHECK_EQ(b.get(), fd);
        CHECK_EQ(a.get(), -1);
        CHECK(is_open(fd));
    }
    CHECK(!is_open(fd));
}
TEST(who_was_moved_from_closes_nothing)
{
    int fd = some_fd(); descriptor b;
    { descriptor a(fd); b = std::move(a); }
    CHECK(is_open(fd));
    CHECK_EQ(b.get(), fd);
}
TEST(moving_into_an_owner_closes_what_it_had)
{
    int one = some_fd(), two = some_fd(); descriptor a(one), b(two);
    b = std::move(a);
    CHECK_EQ(b.get(), one);
    CHECK(!is_open(two));
    CHECK(is_open(one));
    CHECK_EQ(a.get(), -1);
}
TEST(a_descriptor_moved_into_itself_stays_open)
{
    int fd = some_fd(); descriptor a(fd); descriptor &same = a;
    a = std::move(same);
    CHECK_EQ(a.get(), fd);
    CHECK(is_open(fd));
}
TEST(they_can_be_moved_but_not_copied)
{
    CHECK(!std::is_copy_constructible_v<buffer> && !std::is_copy_assignable_v<buffer>);
    CHECK(!std::is_copy_constructible_v<descriptor> && !std::is_copy_assignable_v<descriptor>);
    CHECK(std::is_nothrow_move_constructible_v<buffer> && std::is_nothrow_move_assignable_v<buffer>);
    CHECK(std::is_nothrow_move_constructible_v<descriptor> && std::is_nothrow_move_assignable_v<descriptor>);
}
TEST(reading_a_file)
{
    std::ofstream("file") << "abcdef"; descriptor d(open("file", O_RDONLY));
    buffer first = read_bytes(d, 4), rest = read_bytes(d, 4), end = read_bytes(d, 4);
    CHECK_EQ(text(first), "abcd");
    CHECK_EQ(text(rest), "ef");
    CHECK_EQ(end.size(), 0);
}
TEST(input_that_comes_in_pieces)
{
    int p[2]; CHECK_EQ(pipe(p), 0); descriptor from(p[0]);
    std::thread writer([&] { for (const char *s : { "ab", "c", "def" }) { CHECK(write(p[1], s, strlen(s)) > 0); usleep(20000); } close(p[1]); });
    buffer first = read_bytes(from, 5), rest = read_bytes(from, 5);
    writer.join();
    CHECK_EQ(text(first), "abcde");
    CHECK_EQ(text(rest), "f");
}
TEST(a_descriptor_that_cannot_be_read_throws)
{
    long before = heap.held; int error = 0;
    try { read_bytes(descriptor(), 10); } catch (const std::system_error &e) { error = e.code().value(); }
    CHECK_EQ(error, EBADF);
    CHECK_EQ(heap.held, before);
}
