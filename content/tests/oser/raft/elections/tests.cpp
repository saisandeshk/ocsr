#define main your_main
#include YOURS
#undef main
#include "check.h"
#include <algorithm>
#include <map>

/* A group of nodes, and the wires between them. */
struct Group {
    std::vector<Node> nodes; std::vector<Message> waiting; std::map<int, int> leader_of; /* term, node */
    std::vector<int> side; /* messages pass only between nodes of one side */
    explicit Group(int size) : side(static_cast<std::size_t>(size), 0) { for (int id = 0; id < size; id++) nodes.emplace_back(id, size); }
    Node &operator[](int id) { return nodes[static_cast<std::size_t>(id)]; }
    void look(int id) /* no term may have two leaders */
    {
        if ((*this)[id].role() != Role::Leader) return;
        int first = leader_of.emplace((*this)[id].term(), id).first->second; CHECK_EQ(first, id);
    }
    void send(const std::vector<Message> &all) { waiting.insert(waiting.end(), all.begin(), all.end()); }
    void timeout(int id) { send((*this)[id].timeout()); look(id); }
    void deliver(const Message &m) { if (side[static_cast<std::size_t>(m.from)] != side[static_cast<std::size_t>(m.to)]) return; send((*this)[m.to].receive(m)); look(m.to); }
    /* Carries everything until nobody sends any more. */
    void settle() { for (int n = 0; !waiting.empty(); n++) { CHECK(n < 10000); Message m = waiting.front(); waiting.erase(waiting.begin()); deliver(m); } }
    std::string roles() { std::string s; for (Node &n : nodes) s += n.role() == Role::Leader ? 'L' : n.role() == Role::Candidate ? 'C' : 'F'; return s; }
};
/* The answer to a question, which has to be a vote. */
static Message vote(Node &n, int from, int to, int term) { auto said = n.receive({ Message::AskVote, from, to, term, false }); CHECK_EQ(said.size(), 1u); CHECK(said[0].kind == Message::Vote); CHECK_EQ(said[0].from, to); CHECK_EQ(said[0].to, from); return said[0]; }
static Message yes(int from, int to, int term) { return { Message::Vote, from, to, term, true }; }
/* Who gets messages of this kind: "0 2". */
static std::string to_whom(std::vector<Message> all, Message::Kind kind, int term)
{
    std::sort(all.begin(), all.end(), [](const Message &a, const Message &b) { return a.to < b.to; }); std::string s;
    for (const Message &m : all) { CHECK(m.kind == kind); CHECK_EQ(m.term, term); s += (s.empty() ? "" : " ") + std::to_string(m.to); } return s;
}

TEST(a_node_starts_as_a_follower_in_term_0)
{
    Node n(1, 3); CHECK(n.role() == Role::Follower); CHECK_EQ(n.term(), 0);
}
TEST(when_its_timer_runs_out_it_asks_all_others_for_their_vote)
{
    Node n(1, 4);
    CHECK_EQ(to_whom(n.timeout(), Message::AskVote, 1), "0 2 3");
    CHECK(n.role() == Role::Candidate); CHECK_EQ(n.term(), 1);
}
TEST(more_than_half_of_the_votes_make_a_leader)
{
    Node n(0, 5); n.timeout();
    CHECK(n.receive(yes(3, 0, 1)).empty()); /* two of five, with its own */
    CHECK(n.role() == Role::Candidate);
    CHECK_EQ(to_whom(n.receive(yes(1, 0, 1)), Message::Heartbeat, 1), "1 2 3 4");
    CHECK(n.role() == Role::Leader);
    Node four(0, 4); four.timeout(); four.receive(yes(1, 0, 1));
    CHECK(four.role() == Role::Candidate); /* two of four are only half */
}
TEST(with_one_node_away_the_other_two_elect_a_leader)
{
    Group g(3); g.side = { 0, 0, 1 }; g.timeout(0); g.settle();
    CHECK_EQ(g.roles(), "LFF"); CHECK_EQ(g[1].term(), 1); CHECK_EQ(g[2].term(), 0);
}
TEST(a_repeated_vote_counts_once)
{
    Node n(0, 5); n.timeout();
    for (int i = 0; i < 5; i++) n.receive(yes(3, 0, 1));
    CHECK(n.role() == Role::Candidate);
    n.receive(yes(2, 0, 1));
    CHECK(n.role() == Role::Leader);
}
TEST(a_vote_that_was_refused_does_not_count)
{
    Node n(0, 3); n.timeout(); n.receive({ Message::Vote, 1, 0, 1, false }); n.receive({ Message::Vote, 2, 0, 1, false });
    CHECK(n.role() == Role::Candidate);
}
TEST(a_node_votes_for_one_candidate_in_each_term)
{
    Node n(2, 3);
    CHECK(vote(n, 0, 2, 1).granted); CHECK_EQ(n.term(), 1);
    CHECK(!vote(n, 1, 2, 1).granted);
    CHECK(vote(n, 0, 2, 1).granted); /* the same question again: the first answer may have been lost */
    CHECK(vote(n, 1, 2, 2).granted); /* a new term */
    CHECK(!vote(n, 0, 2, 2).granted);
    CHECK_EQ(n.term(), 2);
}
TEST(a_candidate_has_given_its_vote_to_itself)
{
    Node n(0, 3); n.timeout();
    CHECK(!vote(n, 1, 0, 1).granted);
    CHECK(n.role() == Role::Candidate);
}
TEST(an_old_term_gets_no_vote_and_learns_the_new_one)
{
    Node n(0, 3); vote(n, 1, 0, 5); Message said = vote(n, 2, 0, 3);
    CHECK(!said.granted); CHECK_EQ(said.term, 5); CHECK_EQ(n.term(), 5);
    Node late(2, 3); late.timeout(); late.receive(said);
    CHECK(late.role() == Role::Follower); CHECK_EQ(late.term(), 5);
}
TEST(votes_of_an_earlier_election_do_not_count)
{
    Node n(0, 3); n.timeout(); n.timeout();
    CHECK_EQ(n.term(), 2); CHECK(n.role() == Role::Candidate);
    n.receive(yes(1, 0, 1));
    CHECK(n.role() == Role::Candidate);
    n.receive(yes(1, 0, 2));
    CHECK(n.role() == Role::Leader);
}
TEST(when_all_vote_for_themselves_a_later_term_decides)
{
    Group g(3); for (int id = 0; id < 3; id++) g.timeout(id);
    g.settle();
    CHECK_EQ(g.roles(), "CCC");
    g.timeout(1); g.settle();
    CHECK_EQ(g.roles(), "FLF");
    for (int id = 0; id < 3; id++) CHECK_EQ(g[id].term(), 2);
}
TEST(a_candidate_gives_way_to_the_leader_of_its_term)
{
    Node n(0, 5); n.timeout(); auto said = n.receive({ Message::Heartbeat, 3, 0, 1, false });
    CHECK(n.role() == Role::Follower); CHECK_EQ(n.term(), 1);
    CHECK_EQ(to_whom(said, Message::Seen, 1), "3");
    CHECK(!vote(n, 3, 0, 1).granted); /* its vote of this term is gone all the same */
}
TEST(a_leader_goes_on_with_heartbeats)
{
    Group g(3); g.timeout(2); g.settle();
    CHECK_EQ(to_whom(g[2].timeout(), Message::Heartbeat, 1), "0 1");
    CHECK(g[2].role() == Role::Leader); CHECK_EQ(g[2].term(), 1);
}
TEST(a_leader_steps_down_when_it_hears_of_a_newer_term)
{
    Group g(3); g.timeout(0); g.settle();
    CHECK(vote(g[0], 1, 0, 2).granted);
    CHECK(g[0].role() == Role::Follower); CHECK_EQ(g[0].term(), 2);
}
TEST(two_of_five_never_elect_anyone)
{
    Group g(5); g.side = { 0, 0, 1, 1, 1 };
    for (int i = 0; i < 20; i++) { g.timeout(i % 2); g.settle(); CHECK(g[0].role() != Role::Leader); CHECK(g[1].role() != Role::Leader); }
}
TEST(after_a_split_the_old_leader_steps_down)
{
    Group g(5); g.timeout(0); g.settle();
    CHECK_EQ(g.roles(), "LFFFF");
    g.side = { 0, 0, 1, 1, 1 }; g.timeout(3); g.settle();
    CHECK_EQ(g.roles(), "LFFLF"); /* one leader in term 1, one in term 2 */
    CHECK_EQ(g[0].term(), 1); CHECK_EQ(g[3].term(), 2);
    g.side = { 0, 0, 0, 0, 0 }; g.timeout(0); g.settle(); /* its heartbeats are answered with the newer term */
    CHECK_EQ(g.roles(), "FFFLF"); CHECK_EQ(g[0].term(), 2);
    g.timeout(3); g.settle();
    CHECK_EQ(g.roles(), "FFFLF"); CHECK_EQ(g[1].term(), 2);
}
TEST(a_group_of_one_leads_itself)
{
    Node n(0, 1); CHECK(n.timeout().empty()); CHECK(n.role() == Role::Leader); CHECK_EQ(n.term(), 1);
}
/* Messages are lost, repeated and overtake each other. Group::look sees to it that no term has two leaders. */
TEST(no_term_ever_has_two_leaders)
{
    unsigned dice = 17; auto roll = [&](std::size_t n) { dice = dice * 1103515245u + 12345u; return (dice >> 16) % n; }; std::size_t leaders = 0;
    for (int round = 0; round < 60; round++) {
        Group g(round % 2 ? 5 : 4);
        for (int step = 0; step < 400; step++) {
            if (roll(12) == 0 || g.waiting.empty()) { g.timeout(static_cast<int>(roll(g.nodes.size()))); continue; }
            std::size_t i = roll(g.waiting.size()); Message m = g.waiting[i]; std::size_t luck = roll(10);
            if (luck != 0) g.waiting.erase(g.waiting.begin() + static_cast<long>(i)); /* otherwise it will come again */
            if (luck != 1) g.deliver(m); /* otherwise it is lost */
            if (g.waiting.size() > 60) g.waiting.resize(30);
        }
        leaders += g.leader_of.size();
    }
    CHECK(leaders > 60); /* and there were some */
}
