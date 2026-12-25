#define main your_main
#include YOURS
#undef main
#include "check.h"
#include "heap.h"
#include <fstream>
#include <stdexcept>
#include <string>
using namespace std::string_literals;
using namespace std::string_view_literals;

/* A source that is counted. It throws when it is asked for its bytes for the time `fails_at`. */
static int alive, destroyed;
struct ours : byte_source {
    std::string kept; int fails_at; mutable int asked = 0;
    explicit ours(std::string s, int at = 0) : kept(std::move(s)), fails_at(at) { alive++; }
    ~ours() { alive--; destroyed++; std::fill(kept.begin(), kept.end(), '#'); }
    std::span<const std::byte> bytes() const override { if (++asked == fails_at) throw std::runtime_error("this read fails"); return std::as_bytes(std::span(kept)); }
};
static std::unique_ptr<byte_source> source(std::string s, int fails_at = 0) { return std::make_unique<ours>(std::move(s), fails_at); }
static const std::string A = "\0\2a1\0\2a2\0\2a3"s, B = "\0\5cut"s, C = "\0\2c1\0\2c2"s;

static std::string next(source_reader &r)
{
    outcome o = r.next();
    if (auto *x = std::get_if<record>(&o)) return std::string(reinterpret_cast<const char *>(x->payload.data()), x->payload.size());
    if (auto *f = std::get_if<failure>(&o)) return "broken at " + std::to_string(f->offset);
    return "end";
}
template <class F> static bool throws(F f) { try { f(); return false; } catch (const std::exception &) { return true; } }
static const char *put(const char *path, std::string_view bytes) { std::ofstream(path, std::ios::binary) << bytes; return path; }
static long open_files() { long n = 0; for (int fd = 0; fd < 1024; fd++) n += fcntl(fd, F_GETFD) >= 0; return n; }
static long mapped(std::string_view name) { long n = 0; std::ifstream maps("/proc/self/maps"); for (std::string l; std::getline(maps, l);) n += l.ends_with(name); return n; }

TEST(the_records_of_the_first_source)
{
    source_reader r(source(A));
    CHECK_EQ(next(r), "a1"); CHECK_EQ(next(r), "a2"); CHECK_EQ(next(r), "a3"); CHECK_EQ(next(r), "end");
}
TEST(a_new_source_is_read_from_its_beginning)
{
    source_reader r(source(A)); next(r); next(r);
    r.replace(source(C));
    CHECK_EQ(next(r), "c1"); CHECK_EQ(next(r), "c2"); CHECK_EQ(next(r), "end");
}
TEST(the_old_source_is_destroyed_once)
{
    source_reader r(source(A)); CHECK_EQ(alive, 1);
    r.replace(source(C));
    CHECK_EQ(alive, 1);
    CHECK_EQ(destroyed, 1);
    CHECK_EQ(next(r), "c1");
}
TEST(after_a_refused_source_the_second_record_still_comes)
{
    source_reader r(source(A)); CHECK_EQ(next(r), "a1");
    CHECK(throws([&] { r.replace(source(B)); }));
    CHECK_EQ(next(r), "a2"); CHECK_EQ(next(r), "a3"); CHECK_EQ(next(r), "end");
}
TEST(a_refused_source_is_destroyed_and_the_old_one_lives)
{
    source_reader r(source(A));
    for (int i = 1; i <= 3; i++) {
        CHECK(throws([&] { r.replace(source(B)); }));
        CHECK_EQ(alive, 1);
        CHECK_EQ(destroyed, i);
    }
}
TEST(a_source_that_cannot_be_read_is_refused)
{
    source_reader r(source(A)); next(r);
    CHECK(throws([&] { r.replace(source(C, 1)); }));
    CHECK_EQ(alive, 1);
    CHECK_EQ(next(r), "a2");
}
TEST(whichever_read_fails_either_all_is_old_or_all_is_new)
{
    for (int at = 1; at <= 4; at++) {
        source_reader r(source(A)); next(r);
        if (throws([&] { r.replace(source(C, at)); })) CHECK_EQ(next(r), "a2");
        CHECK_EQ(alive, 1);
    }
    CHECK_EQ(alive, 0);
}
TEST(no_source_is_refused)
{
    source_reader r(source(A)); next(r);
    CHECK(throws([&] { r.replace(nullptr); }));
    CHECK_EQ(next(r), "a2");
}
TEST(an_empty_source_is_accepted)
{
    source_reader r(source(A)); next(r);
    r.replace(source(""));
    CHECK_EQ(next(r), "end");
    CHECK_EQ(alive, 1);
}
TEST(only_the_first_record_decides)
{
    source_reader r(source(A));
    r.replace(source("\0\2ok"s + B));
    CHECK_EQ(next(r), "ok"); CHECK_EQ(next(r), "broken at 4"); CHECK_EQ(next(r), "broken at 4");
    r.replace(source(C)); CHECK_EQ(next(r), "c1");
}
TEST(a_reader_is_not_made_from_a_broken_source)
{
    CHECK(throws([] { source_reader r(source(B)); }));
    CHECK(throws([] { source_reader r(source(A, 1)); }));
    CHECK(throws([] { source_reader r(nullptr); }));
    CHECK_EQ(alive, 0);
}
TEST(the_last_source_goes_with_the_reader)
{
    long blocks = heap.held;
    { source_reader r(source(A)); r.replace(source(C)); r.replace(source(A)); next(r); }
    CHECK_EQ(alive, 0);
    CHECK_EQ(destroyed, 3);
    CHECK_EQ(heap.held, blocks);
}
TEST(a_file_takes_the_place_of_the_source)
{
    source_reader r(source(A)); next(r);
    r.open(put("c.bin", C));
    CHECK_EQ(alive, 0);
    CHECK_EQ(next(r), "c1"); CHECK_EQ(next(r), "c2"); CHECK_EQ(next(r), "end");
}
TEST(files_that_fail_leave_nothing_behind)
{
    put("a.bin", A); put("cut.bin", B); source_reader r(source(A)); r.open("a.bin"); next(r); long before = open_files();
    for (int i = 0; i < 50; i++) {
        CHECK(throws([&] { r.open("none.bin"); }));
        CHECK(throws([&] { r.open("cut.bin"); }));
    }
    CHECK_EQ(open_files(), before);
    CHECK_EQ(mapped("cut.bin"), 0);
    CHECK_EQ(next(r), "a2");
}
