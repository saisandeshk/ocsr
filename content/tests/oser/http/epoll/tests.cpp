#define main your_main
#include YOURS
#undef main
#include "check.h"
#include "heap.h"
#include <memory>
#include <string>
#include <sys/ioctl.h>
#include <system_error>
#include <thread>
#include <vector>

namespace tests { /* so that no name here gets in the way of yours */

static double now() { timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return static_cast<double>(t.tv_sec) * 1e3 + static_cast<double>(t.tv_nsec) / 1e6; }

struct Pipe {
    int in = -1, out = -1;
    Pipe() { open(); }
    ~Pipe() { hang_up(); if (in >= 0) close(in); }
    Pipe(const Pipe &) = delete;
    void open() { int ends[2]; CHECK(pipe2(ends, O_NONBLOCK | O_CLOEXEC) == 0); in = ends[0]; out = ends[1]; }
    void put(std::size_t n) { std::string bytes(n, 'x'); CHECK(::write(out, bytes.data(), n) == static_cast<ssize_t>(n)); }
    void take(std::size_t n) { std::string bytes(n, ' '); CHECK(::read(in, bytes.data(), n) == static_cast<ssize_t>(n)); }
    int left() { int n = 0; ioctl(in, FIONREAD, &n); return n; }
    void hang_up() { if (out >= 0) close(out); out = -1; }
};

/* Writes down which functions were called: "a", "a b". */
struct Log {
    std::string names;
    std::function<void()> note(std::string name) { return [this, name] { names += (names.empty() ? "" : " ") + name; }; }
    std::string read() { return std::exchange(names, ""); }
};

static const Trigger both[] = { Trigger::Level, Trigger::Edge };

TEST(an_empty_pipe_is_not_reported)
{
    for (Trigger t : both) {
        Pipe a; Log log; Watcher w(t); w.add(a.in, log.note("a"));
        CHECK_EQ(w.wait(5), 0); CHECK_EQ(log.read(), "");
    }
}
TEST(the_function_of_the_pipe_with_bytes_is_called)
{
    for (Trigger t : both) {
        Pipe a, b, c; Log log; Watcher w(t);
        w.add(a.in, log.note("a")); w.add(b.in, log.note("b")); w.add(c.in, log.note("c"));
        b.put(1);
        CHECK_EQ(w.wait(1000), 1); CHECK_EQ(log.read(), "b");
    }
}
TEST(level_reports_a_pipe_until_it_is_empty)
{
    Pipe a; Log log; Watcher w(Trigger::Level); w.add(a.in, log.note("a"));
    a.put(10);
    CHECK_EQ(w.wait(1000), 1); a.take(2);
    CHECK_EQ(w.wait(1000), 1); CHECK_EQ(w.wait(1000), 1); CHECK_EQ(log.read(), "a a a");
    a.take(8); CHECK_EQ(w.wait(5), 0);
}
TEST(edge_reports_ten_bytes_once_even_when_eight_are_left)
{
    Pipe a; Log log; Watcher w(Trigger::Edge); w.add(a.in, log.note("a"));
    a.put(10);
    CHECK_EQ(w.wait(1000), 1); a.take(2);
    CHECK_EQ(w.wait(20), 0); CHECK_EQ(a.left(), 8); CHECK_EQ(log.read(), "a");
}
TEST(edge_reports_again_after_new_bytes)
{
    Pipe a; Log log; Watcher w(Trigger::Edge); w.add(a.in, log.note("a"));
    a.put(10); CHECK_EQ(w.wait(1000), 1); a.take(2);
    a.put(1); CHECK_EQ(w.wait(1000), 1); /* the eight old ones did not get lost */ a.take(9);
    CHECK_EQ(w.wait(5), 0);
    a.put(1); CHECK_EQ(w.wait(1000), 1); CHECK_EQ(log.read(), "a a a");
}
TEST(bytes_that_were_there_before_add_are_reported)
{
    for (Trigger t : both) {
        Pipe a; Log log; Watcher w(t);
        a.put(3); w.add(a.in, log.note("a"));
        CHECK_EQ(w.wait(1000), 1); CHECK_EQ(log.read(), "a");
    }
}
TEST(the_end_of_a_pipe_is_reported)
{
    for (Trigger t : both) {
        Pipe a; Log log; Watcher w(t); w.add(a.in, log.note("a"));
        CHECK_EQ(w.wait(0), 0);
        a.hang_up(); CHECK_EQ(w.wait(1000), 1); CHECK_EQ(log.read(), "a");
    }
}
TEST(wait_returns_when_its_time_is_over)
{
    Pipe a; Log log; Watcher w(Trigger::Level); w.add(a.in, log.note("a"));
    double start = now(); CHECK_EQ(w.wait(50), 0); double took = now() - start;
    CHECK(took >= 45); CHECK(took < 1000);
}
TEST(wait_returns_as_soon_as_bytes_come)
{
    Pipe a; Log log; Watcher w(Trigger::Edge); w.add(a.in, log.note("a"));
    std::jthread writer([&] { usleep(30000); a.put(1); });
    double start = now(); CHECK_EQ(w.wait(3000), 1); CHECK(now() - start < 1500);
}
TEST(two_hundred_pipes_are_all_reported)
{
    std::vector<std::unique_ptr<Pipe>> pipes; std::vector<int> called(200); Watcher w(Trigger::Edge);
    for (std::size_t i = 0; i < 200; i++) { pipes.push_back(std::make_unique<Pipe>()); w.add(pipes[i]->in, [&called, i] { called[i]++; }); }
    for (auto &p : pipes) p->put(1);
    for (int all = 0, n; all < 200; all += n) { n = w.wait(1000); CHECK(n > 0); }
    CHECK_EQ(called, std::vector<int>(200, 1)); CHECK_EQ(w.wait(0), 0);
}

TEST(a_removed_pipe_is_not_reported)
{
    for (Trigger t : both) {
        Pipe a, b; Log log; Watcher w(t); w.add(a.in, log.note("a")); w.add(b.in, log.note("b"));
        a.put(1); b.put(1); w.remove(a.in);
        CHECK_EQ(w.wait(1000), 1); CHECK_EQ(log.read(), "b");
    }
}
TEST(a_removed_pipe_can_be_added_again_with_another_function)
{
    for (Trigger t : both) {
        Pipe a; Log log; Watcher w(t); w.add(a.in, log.note("old"));
        a.put(1); CHECK_EQ(w.wait(1000), 1); w.remove(a.in); w.add(a.in, log.note("new"));
        CHECK_EQ(w.wait(1000), 1); CHECK_EQ(log.read(), "old new");
    }
}
TEST(remove_holds_although_another_descriptor_keeps_the_pipe_open)
{
    for (Trigger t : both) {
        Pipe a; Log log; Watcher w(t); w.add(a.in, log.note("a"));
        int copy = dup(a.in), number = a.in; w.remove(a.in); close(a.in); a.put(1); /* the pipe lives on in the copy */
        double start = now(); CHECK_EQ(w.wait(30), 0); CHECK(now() - start >= 25);
        Pipe b; CHECK_EQ(b.in, number); w.add(b.in, log.note("b"));
        CHECK_EQ(w.wait(30), 0); CHECK_EQ(log.read(), "");
        close(copy); a.in = -1;
    }
}
TEST(a_file_cannot_be_watched)
{
    Pipe a; Log log; Watcher w(Trigger::Level); int number;
    {
        FILE *file = tmpfile(); CHECK(file != NULL); number = fileno(file); bool thrown = false;
        try { w.add(number, log.note("file")); } catch (const std::system_error &) { thrown = true; }
        CHECK(thrown); fclose(file);
    }
    CHECK_EQ(w.wait(0), 0);
    Pipe b; CHECK_EQ(b.in, number); w.add(b.in, log.note("b")); b.put(1);
    CHECK_EQ(w.wait(1000), 1); CHECK_EQ(log.read(), "b");
}

/* In these tests two pipes are ready at once, and the first function that is called changes something about the other pipe.
   Which one comes first is not said, so each does it to the other. */
TEST(a_function_can_remove_a_pipe_that_is_ready_too)
{
    for (Trigger t : both) {
        Pipe a, b; Log log; Watcher w(t);
        w.add(a.in, [&] { log.note("one")(); w.remove(b.in); });
        w.add(b.in, [&] { log.note("one")(); w.remove(a.in); });
        a.put(1); b.put(1);
        CHECK_EQ(w.wait(1000), 1); CHECK_EQ(log.read(), "one");
    }
}
TEST(a_new_pipe_with_an_old_number_gets_no_report_that_was_for_the_old_one)
{
    for (Trigger t : both) {
        Pipe a, b, *fresh = nullptr; Log log; Watcher w(t);
        auto replace = [&](Pipe &old) {
            log.note("one")(); int number = old.in; fresh = &old;
            w.remove(old.in); close(old.in); old.hang_up(); old.open(); CHECK_EQ(old.in, number);
            w.add(old.in, log.note("new")); /* and nothing is in it */
        };
        w.add(a.in, [&] { replace(b); }); w.add(b.in, [&] { replace(a); });
        a.put(1); b.put(1);
        CHECK_EQ(w.wait(1000), 1); CHECK_EQ(log.read(), "one");
        w.remove(fresh == &a ? b.in : a.in); CHECK_EQ(w.wait(5), 0);
        fresh->put(1); CHECK_EQ(w.wait(1000), 1); CHECK_EQ(log.read(), "new");
    }
}
TEST(a_function_can_remove_its_own_pipe)
{
    Pipe a; Log log; Watcher w(Trigger::Level); std::string name = "a name that is too long to be kept inside of a string";
    w.add(a.in, [&log, &w, &a, name] { w.remove(a.in); log.note(name)(); }); /* what it holds is there until it returns */
    a.put(1);
    CHECK_EQ(w.wait(1000), 1); CHECK_EQ(log.read(), name); CHECK_EQ(w.wait(5), 0);
}
TEST(a_function_can_add_many_others)
{
    std::vector<std::unique_ptr<Pipe>> more; for (int i = 0; i < 200; i++) more.push_back(std::make_unique<Pipe>());
    Pipe a; Log log; Watcher w(Trigger::Edge);
    struct { std::vector<std::unique_ptr<Pipe>> &more; Log &log; Watcher &w; } its{ more, log, w };
    w.add(a.in, [p = &its] { for (auto &one : p->more) p->w.add(one->in, p->log.note("more")); p->log.note("a")(); });
    a.put(1);
    CHECK_EQ(w.wait(1000), 1); CHECK_EQ(log.read(), "a");
    more[150]->put(1); CHECK_EQ(w.wait(1000), 1); CHECK_EQ(log.read(), "more");
}
TEST(a_watcher_leaves_nothing_open_and_closes_nothing_else)
{
    Pipe a; Log log; int before = dup(0); close(before);
    for (int i = 0; i < 20; i++) { Watcher w(Trigger::Level); w.add(a.in, log.note("a")); CHECK_EQ(w.wait(0), 0); }
    int after = dup(0); close(after); CHECK_EQ(after, before);
    a.put(1); CHECK_EQ(a.left(), 1);
}

} // namespace tests
