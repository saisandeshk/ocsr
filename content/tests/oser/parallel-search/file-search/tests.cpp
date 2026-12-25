#define main your_main
#include YOURS
#undef main
#include "check.h"
#include <fcntl.h>
#include <vector>

static const char *put(const char *path, std::string_view bytes) { std::ofstream(path, std::ios::binary) << bytes; return path; }
static long open_files() { long n = 0; for (int fd = 0; fd < 1024; fd++) n += fcntl(fd, F_GETFD) >= 0; return n; }
static std::vector<std::string> lines(std::string_view bytes)
{
    line_file f(put("text", bytes)); std::vector<std::string> all;
    for (std::string line = "left from before"; f.next(line) && all.size() < 100;) all.push_back(line);
    return all;
}
using list = std::vector<std::string>;

TEST(the_lines_of_a_file)
{
    CHECK_EQ(lines("oak\nelm\noak tree\n"), (list{ "oak", "elm", "oak tree" }));
}
TEST(a_last_line_without_a_line_break)
{
    CHECK_EQ(lines("oak\nelm"), (list{ "oak", "elm" }));
}
TEST(empty_lines_are_lines)
{
    CHECK_EQ(lines("\n\noak\n\n"), (list{ "", "", "oak", "" }));
    CHECK_EQ(lines(""), list{});
}
TEST(after_the_last_line_there_is_none_however_often_one_asks)
{
    line_file f(put("one", "oak\n")); std::string line;
    CHECK(f.next(line)); CHECK(!f.next(line)); CHECK(!f.next(line));
}
TEST(a_missing_file_throws)
{
    bool threw = false;
    try { line_file f("none"); } catch (const std::runtime_error &) { threw = true; }
    CHECK(threw);
}
TEST(a_folder_throws_at_the_latest_when_it_is_read)
{
    bool threw = false; std::string line;
    try { line_file f("."); f.next(line); } catch (const std::runtime_error &) { threw = true; }
    CHECK(threw);
}
TEST(the_file_is_closed_with_the_object)
{
    long before = open_files(); put("text", "oak\nelm\n");
    for (int i = 0; i < 50; i++) { line_file f("text"); std::string line; f.next(line); }
    CHECK_EQ(open_files(), before);
}
TEST(two_files_at_the_same_time)
{
    line_file a(put("a", "oak\nelm\n")), b(put("b", "fir\nash\n")); std::string x, y;
    CHECK(a.next(x)); CHECK(b.next(y)); CHECK_EQ(x, "oak"); CHECK_EQ(y, "fir");
    CHECK(a.next(x)); CHECK(b.next(y)); CHECK_EQ(x, "elm"); CHECK_EQ(y, "ash");
}
TEST(a_line_contains_the_text_anywhere)
{
    CHECK(contains("oak tree", "oak"));
    CHECK(contains("an oak", "oak"));
    CHECK(contains("oak", "oak"));
    CHECK(contains("ooak", "oak"));
    CHECK(!contains("oa k", "oak"));
    CHECK(!contains("Oak", "oak"));
    CHECK(!contains("oa", "oak"));
}
TEST(an_empty_text_is_in_every_line)
{
    CHECK(contains("oak", "")); CHECK(contains("", "")); CHECK(!contains("", "oak"));
}
TEST(only_the_view_counts_and_not_what_lies_behind_it)
{
    std::string_view all = "oak tree";
    CHECK(!contains(all.substr(0, 2), "oak"));
    CHECK(contains(all, std::string_view("oakum").substr(0, 3)));
}
