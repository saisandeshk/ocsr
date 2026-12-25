#include YOURS
#include "check.h"
#include "heap.h"
#include <fcntl.h>
#include <fstream>
#include <string>
using namespace std::string_literals;
using namespace std::string_view_literals;

static const std::string A = "\0\2a1\0\0\0\2a3"s, C = "\0\2c1\0\2c2"s, cut = "\0\5cut"s, late = "\0\2Hi\0\0\0\5cut"s;
static const char *put(const char *path, std::string_view bytes) { std::ofstream(path, std::ios::binary) << bytes; return path; }
static long open_files() { long n = 0; for (int fd = 0; fd < 1024; fd++) n += fcntl(fd, F_GETFD) >= 0; return n; }
static long mapped(std::string_view name) { long n = 0; std::ifstream maps("/proc/self/maps"); for (std::string l; std::getline(maps, l);) n += l.ends_with(name); return n; }
/* The same bytes in both kinds of source. */
static std::unique_ptr<byte_source> source(bool file, const char *name, const std::string &bytes)
{
    if (file) return std::make_unique<file_source>(put(name, bytes));
    return std::make_unique<memory_source>(std::as_bytes(std::span(bytes)));
}
static std::string next(source_reader &r)
{
    outcome o = r.next();
    if (auto *x = std::get_if<record>(&o)) return "[" + std::string(reinterpret_cast<const char *>(x->payload.data()), x->payload.size()) + "]";
    if (auto *f = std::get_if<failure>(&o)) return (f->what == problem::short_header ? "short header at " : f->what == problem::short_body ? "short body at " : "too long at ") + std::to_string(f->offset);
    return "end";
}
template <class F> static bool throws(F f) { try { f(); return false; } catch (const std::exception &) { return true; } }

TEST(files_and_memory_give_the_same_records)
{
    for (bool file : { true, false }) {
        source_reader r(source(file, "a", A));
        CHECK_EQ(next(r), "[a1]"); CHECK_EQ(next(r), "[]"); CHECK_EQ(next(r), "[a3]"); CHECK_EQ(next(r), "end");
    }
}
TEST(a_truncated_record_fails_at_the_same_offset_in_both)
{
    for (bool file : { true, false }) {
        source_reader r(source(file, "late", late));
        CHECK_EQ(next(r), "[Hi]"); CHECK_EQ(next(r), "[]"); CHECK_EQ(next(r), "short body at 6");
    }
}
TEST(a_refused_source_changes_nothing_whatever_the_kinds)
{
    for (bool from : { true, false })
        for (bool to : { true, false }) {
            source_reader r(source(from, "a", A)); CHECK_EQ(next(r), "[a1]");
            CHECK(throws([&] { r.replace(source(to, "cut", cut)); }));
            CHECK_EQ(next(r), "[]");
            r.replace(source(to, "c", C));
            CHECK_EQ(next(r), "[c1]");
        }
}
TEST(failing_a_hundred_times_leaves_nothing_behind)
{
    put("cut.bin", cut); put("late.bin", late); long files = open_files(), blocks = heap.held;
    for (int i = 0; i < 100; i++) {
        CHECK(throws([] { source_reader r(std::make_unique<file_source>("cut.bin")); }));
        CHECK(throws([] { file_source none("none.bin"); }));
        CHECK(throws([] { file_source folder("."); }));
        source_reader r(std::make_unique<file_source>("late.bin"));
        CHECK(throws([&] { r.open("cut.bin"); }));
        CHECK_EQ(next(r), "[Hi]");
    }
    CHECK_EQ(open_files(), files);
    CHECK_EQ(mapped("cut.bin") + mapped("late.bin"), 0);
    CHECK_EQ(heap.held, blocks);
}
TEST(an_empty_file_is_a_source)
{
    source_reader r(std::make_unique<file_source>(put("empty", "")));
    CHECK_EQ(next(r), "end");
    r.open(put("c", C)); CHECK_EQ(next(r), "[c1]");
}
