#define main your_main
#include YOURS
#undef main
#include "check.h"
#include <algorithm>

using Entries = std::vector<Entry>;
/* A log by its terms: logged({1, 1, 2}) has the commands 1a 1b 2c. */
static Entries logged(std::initializer_list<int> terms) { Entries all; char letter = 'a'; for (int t : terms) all.push_back({ t, std::to_string(t) + letter++ }); return all; }
static std::string text(const Entries &log) { std::string s; for (const Entry &e : log) s += (s.empty() ? "" : " ") + e.command + "@" + std::to_string(e.term); return s; }
static std::string text(const std::vector<std::string> &all) { std::string s; for (const auto &c : all) s += (s.empty() ? "" : " ") + c; return s; }
static Entries part(const Entries &log, int from, int to) { return { log.begin() + from, log.begin() + to }; }
/* Sends a follower what it should get now, and brings the answer back. */
static bool round_trip(Leader &l, Follower &f, int to) { Answer a = f.receive(l.next(to)); l.receive(a); return a.ok; }
/* Until the follower has everything. It may take one message more than there are entries. */
static void catch_up(Leader &l, Follower &f, int to) { int left = static_cast<int>(l.log().size()) + 2; while (!round_trip(l, f, to)) CHECK(--left > 0); CHECK_EQ(text(f.log()), text(l.log())); }

TEST(two_of_three_commit_and_the_third_catches_up)
{
    Leader a(0, 3, 1, {}); Follower b(1, 1, {}), c(2, 1, {});
    CHECK_EQ(a.propose("put red 1"), 1);
    CHECK_EQ(a.committed(), 0);
    CHECK(round_trip(a, b, 1));
    CHECK_EQ(a.committed(), 1); CHECK_EQ(text(a.applied()), "put red 1");
    round_trip(a, b, 1);
    CHECK_EQ(text(b.applied()), "put red 1");
    Append last = a.next(2);
    a.receive(c.receive(last)); c.receive(last); c.receive(last);
    CHECK_EQ(c.log().size(), 1u); CHECK_EQ(text(c.applied()), "put red 1");
}
TEST(a_follower_takes_what_fits_the_end_of_its_log)
{
    Follower f(1, 2, logged({ 1, 1 })); Entries all = logged({ 1, 1, 2, 2 });
    Answer a = f.receive({ 0, 1, 2, 2, 1, part(all, 2, 4), 0 });
    CHECK(a.ok); CHECK_EQ(a.upto, 4); CHECK_EQ(a.from, 1); CHECK_EQ(a.to, 0);
    CHECK_EQ(text(f.log()), text(all)); CHECK_EQ(f.committed(), 0);
}
TEST(a_gap_is_refused)
{
    Follower f(1, 1, logged({ 1 }));
    CHECK(!f.receive({ 0, 1, 1, 3, 1, { { 1, "x" } }, 0 }).ok);
    CHECK_EQ(text(f.log()), "1a@1");
}
TEST(another_term_right_before_is_refused)
{
    Follower f(1, 2, logged({ 1, 1 }));
    CHECK(!f.receive({ 0, 1, 2, 2, 2, { { 2, "x" } }, 2 }).ok);
    CHECK_EQ(text(f.log()), "1a@1 1b@1"); CHECK_EQ(f.committed(), 0);
}
TEST(a_leader_of_an_older_term_is_refused)
{
    Follower f(1, 3, logged({ 1 }));
    CHECK(!f.receive({ 0, 1, 2, 1, 1, { { 2, "x" } }, 1 }).ok);
    CHECK(f.receive({ 2, 1, 4, 1, 1, { { 4, "y" } }, 0 }).ok); /* now it is in term 4 */
    CHECK(!f.receive({ 0, 1, 3, 1, 1, { { 3, "x" } }, 0 }).ok);
    CHECK_EQ(text(f.log()), "1a@1 y@4"); CHECK_EQ(f.committed(), 0);
}
TEST(entries_that_conflict_make_room_with_all_after_them)
{
    Follower f(1, 3, logged({ 1, 1, 2, 2, 2 }));
    CHECK(f.receive({ 0, 1, 3, 1, 1, { { 1, "1b" }, { 3, "new" } }, 0 }).ok);
    CHECK_EQ(text(f.log()), "1a@1 1b@1 new@3");
}
TEST(the_same_append_twice_changes_nothing)
{
    Follower f(1, 1, {}); Append m{ 0, 1, 1, 0, 0, logged({ 1, 1 }), 0 };
    CHECK(f.receive(m).ok); CHECK(f.receive(m).ok);
    CHECK_EQ(text(f.log()), "1a@1 1b@1");
}
TEST(a_late_append_does_not_cut_the_log)
{
    Follower f(1, 1, {}); Entries all = logged({ 1, 1, 1, 1 });
    f.receive({ 0, 1, 1, 0, 0, all, 0 });
    Answer a = f.receive({ 0, 1, 1, 0, 0, part(all, 0, 2), 0 });
    CHECK(a.ok); CHECK_EQ(a.upto, 2); /* that is what this message has shown */
    CHECK_EQ(text(f.log()), text(all));
    CHECK(f.receive({ 0, 1, 1, 1, 1, {}, 0 }).ok);
    CHECK_EQ(text(f.log()), text(all));
}
TEST(a_heartbeat_tells_an_idle_follower_what_is_committed)
{
    Follower f(1, 1, logged({ 1, 1, 1 }));
    CHECK(f.receive({ 0, 1, 1, 3, 1, {}, 2 }).ok);
    CHECK_EQ(f.committed(), 2); CHECK_EQ(text(f.applied()), "1a 1b");
    f.receive({ 0, 1, 1, 3, 1, {}, 1 }); /* an older one, late */
    CHECK_EQ(f.committed(), 2); CHECK_EQ(text(f.applied()), "1a 1b");
}
TEST(entries_that_were_not_compared_are_not_committed)
{
    Follower f(1, 3, logged({ 1, 1, 2, 2 })); /* the last two are wrong, and nobody has said so yet */
    CHECK(f.receive({ 0, 1, 3, 2, 1, {}, 4 }).ok);
    CHECK_EQ(f.committed(), 2); CHECK_EQ(text(f.applied()), "1a 1b");
    CHECK(f.receive({ 0, 1, 3, 2, 1, { { 3, "x" }, { 3, "y" } }, 4 }).ok);
    CHECK_EQ(text(f.applied()), "1a 1b x y");
}
TEST(the_leader_goes_back_until_the_logs_meet)
{
    Entries right = logged({ 1, 1, 1, 4, 4, 5, 5, 6, 6, 6 });
    Entries others[] = { logged({ 1, 1, 1, 4, 4, 5, 5, 6, 6 }), logged({ 1, 1, 1, 4 }), logged({ 1, 1, 1, 4, 4, 5, 5, 6, 6, 6, 6 }), logged({ 1, 1, 1, 4, 4, 5, 5, 6, 6, 6, 7, 7 }),
        logged({ 1, 1, 1, 4, 4, 4, 4 }), logged({ 1, 1, 1, 2, 2, 2, 3, 3, 3, 3, 3 }), {} };
    for (const Entries &other : others) {
        Leader l(0, 3, 8, right); Follower f(1, 7, other);
        l.propose("new"); catch_up(l, f, 1);
        CHECK_EQ(l.committed(), 11);
        CHECK(l.next(1).entries.empty());
    }
}
TEST(more_than_half_of_all_nodes_have_to_have_it)
{
    Leader l(2, 5, 1, {}); Follower a(0, 1, {}), b(1, 1, {});
    l.propose("x"); round_trip(l, a, 0);
    CHECK_EQ(l.committed(), 0); /* two of five */
    round_trip(l, b, 1);
    CHECK_EQ(l.committed(), 1);
    Leader four(0, 4, 1, {}); four.propose("x"); four.receive({ 1, 0, true, 1 });
    CHECK_EQ(four.committed(), 0); /* two of four are only half */
    Leader alone(0, 1, 1, {}); alone.propose("x");
    CHECK_EQ(alone.committed(), 1);
}
TEST(an_answer_that_comes_twice_counts_once)
{
    Leader l(0, 5, 1, {}); l.propose("x");
    for (int i = 0; i < 5; i++) l.receive({ 3, 0, true, 1 });
    CHECK_EQ(l.committed(), 0);
}
TEST(an_answer_that_comes_late_takes_nothing_back)
{
    Leader l(0, 3, 1, {}); Follower f(1, 1, {});
    l.propose("x"); Answer first = f.receive(l.next(1)); l.receive(first);
    l.propose("y"); round_trip(l, f, 1);
    CHECK_EQ(l.committed(), 2);
    l.receive(first);
    CHECK_EQ(l.committed(), 2); CHECK(l.next(1).entries.empty());
}
TEST(entries_of_older_terms_wait_for_one_of_the_leaders_own)
{
    Leader l(0, 3, 4, logged({ 1, 2 })); Follower f(1, 3, logged({ 1 }));
    catch_up(l, f, 1);
    CHECK_EQ(l.committed(), 0); /* two of three have the entry of term 2, and it could still be lost */
    l.propose("mine"); round_trip(l, f, 1);
    CHECK_EQ(l.committed(), 3); CHECK_EQ(text(l.applied()), "1a 2b mine");
}
/* Messages are lost, repeated and overtake each other. What is committed anywhere stays what it is. */
TEST(all_apply_the_same_commands_in_the_same_order)
{
    unsigned dice = 29; auto roll = [&](std::size_t n) { dice = dice * 1103515245u + 12345u; return (dice >> 16) % n; };
    for (int round = 0; round < 25; round++) {
        Leader l(0, 5, 9, logged({ 1, 1, 2, 5 })); Follower f[] = { { 1, 8, logged({ 1, 1 }) }, { 2, 8, logged({ 1, 1, 2, 5, 5 }) }, { 3, 8, logged({ 1, 3, 3, 3, 3, 3 }) }, { 4, 8, {} } };
        std::vector<Append> down; std::vector<Answer> up; std::vector<std::string> known; int n = 0;
        for (int step = 0; step < 600; step++) {
            std::size_t what = roll(10);
            if (what == 0 && n < 30) l.propose("c" + std::to_string(n++));
            else if (what < 4) down.push_back(l.next(static_cast<int>(1 + roll(4))));
            else if (what < 7 && !down.empty()) { std::size_t i = roll(down.size()); Append m = down[i]; if (roll(4)) down.erase(down.begin() + static_cast<long>(i)); up.push_back(f[m.to - 1].receive(m)); }
            else if (!up.empty()) { std::size_t i = roll(up.size()); Answer a = up[i]; if (roll(4)) up.erase(up.begin() + static_cast<long>(i)); if (roll(6)) l.receive(a); }
            auto look = [&](const std::vector<std::string> &applied, int committed) { CHECK_EQ(static_cast<int>(applied.size()), committed); for (std::size_t i = 0; i < applied.size(); i++) { if (i == known.size()) known.push_back(applied[i]); CHECK_EQ(applied[i], known[i]); } };
            look(l.applied(), l.committed()); for (Follower &x : f) look(x.applied(), x.committed());
        }
        l.propose("last"); /* and now the network is well again */
        for (int i = 0; i < 4; i++) catch_up(l, f[i], i + 1);
        for (int i = 0; i < 4; i++) { round_trip(l, f[i], i + 1); CHECK_EQ(text(f[i].applied()), text(l.applied())); }
        CHECK_EQ(l.committed(), static_cast<int>(l.log().size()));
    }
}
