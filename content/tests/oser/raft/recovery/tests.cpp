#define main your_main
#include YOURS
#undef main
#include "check.h"
#include <algorithm>
#include <deque>
#include <map>
#include <memory>
#include <random>
#include <set>
#include <stdexcept>

using Entries = std::vector<Entry>;
using Messages = std::vector<Message>;

/* The disk of one node. It says what was saved, and can break. */
struct Disk : Storage {
    Saved kept;
    bool broken = false;
    Saved load() override { return kept; }
    void save(const Saved &s) override
    {
        if (broken)
            throw std::runtime_error("no space left on the disk");
        kept = s;
    }
};
/* A log by its terms: logged({1, 1, 2}) has the commands 1a 1b 2c. */
static Entries logged(std::initializer_list<int> terms)
{
    Entries all;
    char letter = 'a';
    for (int t : terms)
        all.push_back({t, std::to_string(t) + letter++});
    return all;
}
static std::string text(const Entries &log)
{
    std::string s;
    for (const Entry &e : log)
        s += (s.empty() ? "" : " ") + e.command + "@" + std::to_string(e.term);
    return s;
}
static std::string text(const std::vector<std::string> &all)
{
    std::string s;
    for (const auto &c : all)
        s += (s.empty() ? "" : " ") + c;
    return s;
}
static Message ask_vote(int from, int to, int term, int last, int last_term)
{
    Message m{Message::AskVote, from, to, term};
    m.last = last;
    m.last_term = last_term;
    return m;
}
static Message append(int from, int to, int term, int before, int before_term, Entries entries, int committed)
{
    Message m{Message::Append, from, to, term};
    m.before = before;
    m.before_term = before_term;
    m.entries = entries;
    m.committed = committed;
    return m;
}
/* The one answer to a message that has one. */
static Message answer(Node &n, const Message &m)
{
    Messages all = n.receive(m);
    CHECK_EQ(all.size(), 1u);
    CHECK_EQ(all[0].from, m.to);
    CHECK_EQ(all[0].to, m.from);
    return all[0];
}
template <class F> static bool throws(F f)
{
    try {
        f();
    } catch (const std::exception &) {
        return true;
    }
    return false;
}

/* Some nodes, the messages between them, and those that are cut off. */
struct Group {
    int size;
    std::vector<Disk> disks;
    std::vector<std::unique_ptr<Node>> nodes;
    std::deque<Message> wires;
    std::set<int> cut;

    explicit Group(int size) : size(size), disks(size), nodes(size)
    {
        for (int i = 0; i < size; i++)
            start(i);
    }
    /* Starts a node with what its disk has. Before the first time that is nothing. */
    void start(int i) { nodes[i] = std::make_unique<Node>(i, size, disks[i]); }
    void holds(int i, Entries log, int term)
    {
        disks[i].kept = {term, -1, log};
        start(i);
    }
    Node &operator[](int i) { return *nodes[i]; }
    void send(const Messages &all)
    {
        for (const Message &m : all)
            if (!cut.count(m.from) && !cut.count(m.to))
                wires.push_back(m);
    }
    /* Carries messages until nobody has anything more to say. */
    void settle(const Messages &first)
    {
        send(first);
        for (int left = 5000; !wires.empty(); wires.pop_front()) {
            CHECK(--left > 0);
            send(nodes[wires.front().to]->receive(wires.front()));
        }
    }
    void timeout(int i) { settle(nodes[i]->timeout()); }
    void propose(int i, const std::string &command) { settle(nodes[i]->propose(command)); }
    /* What the leader has committed reaches the others with its next messages. */
    void spread(int leader)
    {
        timeout(leader);
        timeout(leader);
    }
};

TEST(a_vote_is_saved_before_it_is_given)
{
    Disk d;
    Node n(0, 3, d);
    Message v = answer(n, ask_vote(1, 0, 1, 0, 0));
    CHECK(v.kind == Message::Vote);
    CHECK(v.granted);
    CHECK_EQ(d.kept.vote, 1);
    CHECK_EQ(d.kept.term, 1);
}
TEST(a_restarted_voter_does_not_vote_twice_in_one_term)
{
    Disk d;
    {
        Node n(0, 3, d);
        n.receive(ask_vote(1, 0, 1, 0, 0));
    }
    Node again(0, 3, d);
    CHECK(!answer(again, ask_vote(2, 0, 1, 0, 0)).granted);
    CHECK(answer(again, ask_vote(1, 0, 1, 0, 0)).granted); /* the same question again */
    CHECK(answer(again, ask_vote(2, 0, 2, 0, 0)).granted); /* a new term, a new vote */
    CHECK_EQ(d.kept.vote, 2);
}
TEST(a_candidate_saves_its_own_vote_before_it_asks_others)
{
    Disk d;
    {
        Node n(0, 3, d);
        CHECK_EQ(n.timeout().size(), 2u);
        CHECK_EQ(d.kept.term, 1);
        CHECK_EQ(d.kept.vote, 0);
    }
    Node again(0, 3, d);
    CHECK(again.role() == Role::Follower);
    CHECK_EQ(again.term(), 1);
    CHECK(!answer(again, ask_vote(1, 0, 1, 0, 0)).granted);
}
TEST(a_newer_term_is_remembered_when_the_vote_is_refused)
{
    Disk d;
    d.kept = {1, -1, logged({1, 1})};
    {
        Node n(0, 3, d);
        Message v = answer(n, ask_vote(1, 0, 5, 1, 1));
        CHECK(!v.granted);
        CHECK_EQ(v.term, 5);
        CHECK_EQ(d.kept.term, 5);
    }
    Node again(0, 3, d);
    CHECK_EQ(again.term(), 5);
    CHECK(!answer(again, append(1, 0, 4, 2, 1, {{4, "old"}}, 0)).ok);
}
TEST(entries_are_saved_before_they_are_acknowledged)
{
    Disk d;
    Node n(0, 3, d);
    Message a = answer(n, append(1, 0, 1, 0, 0, logged({1, 1}), 0));
    CHECK(a.kind == Message::Answer);
    CHECK(a.ok);
    CHECK_EQ(a.upto, 2);
    CHECK_EQ(text(d.kept.log), "1a@1 1b@1");
    CHECK(answer(n, append(2, 0, 2, 1, 1, {{2, "new"}}, 0)).ok);
    CHECK_EQ(text(d.kept.log), "1a@1 new@2");
}
TEST(a_leader_saves_a_command_before_it_sends_it)
{
    Group g(3);
    g.timeout(0);
    CHECK(g[0].role() == Role::Leader);
    CHECK_EQ(g[0].propose("set x 1").size(), 2u);
    CHECK_EQ(text(g.disks[0].kept.log), "set x 1@1");
}
TEST(with_a_broken_disk_nothing_is_said)
{
    Disk vote, log, election;
    Node a(0, 3, vote), b(0, 3, log), c(0, 3, election);
    vote.broken = log.broken = election.broken = true;
    CHECK(throws([&] { a.receive(ask_vote(1, 0, 1, 0, 0)); }));
    CHECK(throws([&] { b.receive(append(1, 0, 1, 0, 0, logged({1}), 0)); }));
    CHECK(throws([&] { c.timeout(); }));
    Group g(3);
    g.timeout(0);
    g.disks[0].broken = true;
    CHECK(throws([&] { g[0].propose("lost"); }));
}
TEST(the_last_term_decides_and_the_length_only_between_equals)
{
    auto granted = [](Entries mine, int last, int last_term) {
        Disk d;
        d.kept = {4, -1, mine};
        Node n(0, 3, d);
        return answer(n, ask_vote(1, 0, 5, last, last_term)).granted;
    };
    CHECK(granted(logged({1, 1, 1}), 1, 2)); /* shorter, but with a later end */
    CHECK(!granted(logged({1, 2}), 9, 1));   /* longer, but with an older end */
    CHECK(!granted(logged({1, 2, 2}), 2, 2));
    CHECK(granted(logged({1, 2, 2}), 3, 2));
    CHECK(granted(logged({1, 2, 2}), 4, 2));
    CHECK(!granted(logged({1}), 0, 0));
    CHECK(granted({}, 0, 0));
}
TEST(a_high_term_alone_wins_no_election)
{
    Group g(3);
    g.timeout(0);
    g.cut = {2};
    g.propose(0, "set x 1");
    for (int i = 0; i < 5; i++)
        g.timeout(2);
    CHECK_EQ(g[2].term(), 6);
    g.cut = {};
    g.timeout(2);
    CHECK(g[2].role() != Role::Leader);
    CHECK_EQ(g[0].term(), 7); /* but everybody has heard of it */
    g.timeout(1);
    CHECK(g[1].role() == Role::Leader);
    CHECK_EQ(text(g[2].log()), "set x 1@1");
}
TEST(what_only_the_old_leader_has_can_disappear)
{
    Group g(3);
    g.timeout(0);
    g.propose(0, "set x 1");
    g.cut = {0};
    g.propose(0, "set x 2");
    CHECK_EQ(g[0].committed(), 1);
    g.timeout(1);
    CHECK(g[1].role() == Role::Leader);
    g.propose(1, "set x 3");
    CHECK_EQ(g[1].committed(), 2);
    g.start(0); /* the old leader crashes and comes back */
    CHECK_EQ(text(g[0].log()), "set x 1@1 set x 2@1");
    g.cut = {};
    g.spread(1);
    for (int i = 0; i < 3; i++) {
        CHECK_EQ(text(g[i].log()), "set x 1@1 set x 3@2");
        CHECK_EQ(text(g[i].applied()), "set x 1 set x 3");
        CHECK_EQ(text(g.disks[i].kept.log), "set x 1@1 set x 3@2");
    }
}
TEST(what_is_committed_survives_a_crash_of_all)
{
    Group g(3);
    g.timeout(0);
    g.cut = {2};
    g.propose(0, "set x 1");
    CHECK_EQ(g[0].committed(), 1);
    g.cut = {};
    for (int i = 0; i < 3; i++)
        g.start(i);
    CHECK_EQ(g[0].committed(), 0); /* nobody knows any more how far it went */
    g.timeout(2);
    CHECK(g[2].role() != Role::Leader);
    g.timeout(1);
    CHECK(g[1].role() == Role::Leader);
    g.propose(1, "set y 1");
    g.spread(1);
    for (int i = 0; i < 3; i++)
        CHECK_EQ(text(g[i].applied()), "set x 1 set y 1");
}
TEST(an_entry_of_an_older_term_is_not_committed_by_counting)
{
    Group g(3);
    g.holds(0, logged({1, 2}), 3);
    g.holds(1, logged({1}), 3);
    g.holds(2, logged({1, 3}), 3);
    g.cut = {2};
    g.timeout(0);
    CHECK(g[0].role() == Role::Leader);
    CHECK_EQ(text(g[1].log()), "1a@1 2b@2");
    CHECK_EQ(g[0].committed(), 0); /* node 2 could still win, and replace it */
    g.cut = {0};
    g.timeout(2); /* in this term node 1 has already voted */
    g.timeout(2);
    CHECK(g[2].role() == Role::Leader);
    CHECK_EQ(text(g[1].log()), "1a@1 3b@3");
    g.propose(2, "now");
    CHECK_EQ(g[2].committed(), 3); /* with one of its own term the others come along */
}
TEST(crashes_and_lost_repeated_and_late_messages_never_take_back_what_was_committed)
{
    for (unsigned seed = 1; seed <= 40; seed++) {
        std::mt19937 dice(seed);
        auto roll = [&](int n) { return static_cast<int>(dice() % n); };
        Group g(3);
        std::map<int, int> leaders;     /* who led in a term */
        std::map<int, std::string> all; /* what was committed at an index */
        auto look = [&] {
            for (int i = 0; i < 3; i++) {
                Node &n = g[i];
                if (n.role() == Role::Leader)
                    CHECK_EQ(leaders.emplace(n.term(), i).first->second, i);
                Entries log = n.log();
                CHECK(n.committed() <= static_cast<int>(log.size()));
                for (int k = 0; k < n.committed(); k++)
                    CHECK_EQ(all.emplace(k, text({log[k]})).first->second, text({log[k]}));
            }
        };
        int commands = 0;
        for (int step = 0; step < 500; step++) {
            int i = roll(3), what = roll(100);
            if (what < 6)
                g.send(g[i].timeout());
            else if (what < 9)
                g.start(i);
            else if (what < 20 && g[i].role() == Role::Leader)
                g.send(g[i].propose("c" + std::to_string(++commands)));
            else if (!g.wires.empty()) {
                std::size_t at = roll(static_cast<int>(std::min<std::size_t>(g.wires.size(), 4)));
                Message m = g.wires[at];
                if (what >= 28) /* otherwise it will arrive once more */
                    g.wires.erase(g.wires.begin() + at);
                if (what >= 36) /* otherwise it is lost, or still under way */
                    g.send(g[m.to].receive(m));
            }
            look();
        }
        /* In the end everything gets through, and all agree. */
        g.settle({});
        int leader = -1;
        for (int i = 0; leader < 0; i++) {
            CHECK(i < 30);
            g.timeout(i % 3);
            if (g[i % 3].role() == Role::Leader)
                leader = i % 3;
        }
        g.propose(leader, "last");
        g.spread(leader);
        look();
        for (int i = 0; i < 3; i++) {
            CHECK_EQ(text(g[i].log()), text(g[leader].log()));
            CHECK_EQ(g[i].committed(), static_cast<int>(g[leader].log().size()));
        }
    }
}
