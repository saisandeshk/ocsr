#define main your_main
#include YOURS
#undef main
#include "check.h"
#include <atomic>
#include <thread>
#include <vector>

/* A lock that counts how it is taken. */
struct spy {
    static inline std::atomic<int> alone, shared, held; std::shared_mutex m;
    void lock() { m.lock(); alone++; held++; }
    bool try_lock() { bool ok = m.try_lock(); alone += ok; held += ok; return ok; }
    void unlock() { held--; m.unlock(); }
    void lock_shared() { m.lock_shared(); shared++; held++; }
    bool try_lock_shared() { bool ok = m.try_lock_shared(); shared += ok; held += ok; return ok; }
    void unlock_shared() { held--; m.unlock_shared(); }
};
template <class M> static std::string shown(const match_table<M> &t, std::string_view name) { auto e = t.find(name); return e ? std::to_string(e->count) + " in version " + std::to_string(e->version) : "nothing"; }

template <class M> static void basics()
{
    match_table<M> t;
    CHECK_EQ(shown(t, "a.txt"), "nothing");
    t.set("a.txt", 7); CHECK_EQ(shown(t, "a.txt"), "7 in version 1");
    t.set("a.txt", 5); CHECK_EQ(shown(t, "a.txt"), "5 in version 2");
    t.set("a.txt", 5); CHECK_EQ(shown(t, "a.txt"), "5 in version 3");
    CHECK_EQ(shown(t, "a.tx"), "nothing");
    CHECK_EQ(shown(t, "a.tx"), "nothing"); /* asking does not make an entry */
    t.set("b.txt", 0); CHECK_EQ(shown(t, "b.txt"), "0 in version 1");
    CHECK_EQ(shown(t, "a.txt"), "5 in version 3");
}
/* One writer and four readers. The count always belongs to its version. The readers pause now and then: a lock may prefer them. */
template <class M> static void together()
{
    match_table<M> t; t.set("a.txt", 7); std::atomic<bool> done = false; std::atomic<int> wrong = 0, back = 0;
    {
        std::vector<std::jthread> readers;
        for (int i = 0; i < 4; i++)
            readers.emplace_back([&] { long last = 0; for (int n = 1; !done; n++) { if (n % 16 == 0) usleep(20); auto e = t.find("a.txt"); if (!e || e->count != 7 * e->version) wrong++; else { back += e->version < last; last = e->version; } } });
        for (long v = 2; v <= 2000; v++) { t.set("a.txt", 7 * v); t.set("b" + std::to_string(v % 50), v); if (v % 100 == 0) usleep(100); }
        done = true;
    }
    CHECK_EQ(wrong.load(), 0);
    CHECK_EQ(back.load(), 0);
    CHECK_EQ(shown(t, "a.txt"), "14000 in version 2000");
}
template <class M> static void writers()
{
    match_table<M> t;
    { std::vector<std::jthread> all; for (int i = 0; i < 4; i++) all.emplace_back([&] { for (int k = 0; k < 2000; k++) t.set("a.txt", k); }); }
    CHECK_EQ(t.find("a.txt")->version, 8000);
}

TEST(entries_with_a_mutex) { basics<std::mutex>(); }
TEST(entries_with_a_reader_writer_lock) { basics<std::shared_mutex>(); }
TEST(readers_see_only_complete_versions_with_a_mutex) { together<std::mutex>(); }
TEST(readers_see_only_complete_versions_with_a_reader_writer_lock) { together<std::shared_mutex>(); }
TEST(no_version_is_lost_between_writers) { writers<std::mutex>(); writers<std::shared_mutex>(); }
TEST(a_reader_shares_the_lock)
{
    match_table<spy> t; t.set("a.txt", 1); int alone = spy::alone, shared = spy::shared;
    t.find("a.txt"); t.find("none");
    CHECK_EQ(spy::alone - alone, 0);
    CHECK_EQ(spy::shared - shared, 2);
}
TEST(a_writer_has_the_lock_for_itself)
{
    match_table<spy> t; int shared = spy::shared;
    t.set("a.txt", 1);
    CHECK_EQ(spy::alone.load(), 1);
    t.set("a.txt", 2);
    CHECK_EQ(spy::alone.load(), 2);
    CHECK_EQ(spy::shared - shared, 0);
}
TEST(the_lock_is_free_afterwards)
{
    match_table<spy> t; t.set("a.txt", 1); CHECK_EQ(spy::held.load(), 0);
    t.find("a.txt"); t.find("none"); CHECK_EQ(spy::held.load(), 0);
}
