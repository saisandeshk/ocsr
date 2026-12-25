#define main your_main
#include YOURS
#undef main
#include "check.h"
#include <map>
#include <set>
#include <utility>

/* Some groups, the directory and the time. A group knows its requests by client and number, as yours do. */
struct Town : World {
    struct Group {
        int leader = 0;
        std::set<int> silent;     /* these do not answer */
        bool forgetful = false;   /* the leader does the next write, and its answer is lost */
        std::map<int, int> names; /* what a node says who leads. -1: it does not know */
        std::map<std::string, std::string> data;
        std::map<int, std::pair<int, std::string>> last; /* of each client */
        int writes = 0;
    };
    std::vector<Group> groups;
    Placement table;
    std::string asked; /* "0.2 " is node 2 of group 0 */
    int directory = 0, time = 0, latest = -1;

    Town(int count, std::vector<Range> ranges) : groups(count), table{1, ranges} {}
    Placement placement() override
    {
        directory++;
        time += 50;
        return table;
    }
    int home(const std::string &key) const
    {
        int g = 0;
        for (const Range &r : table.ranges)
            if (r.from <= key)
                g = r.group;
        return g;
    }
    Reply send(int group, int node, const Request &r) override
    {
        CHECK(group >= 0 && group < static_cast<int>(groups.size()));
        CHECK(node >= 0 && node < 3);
        CHECK(asked.size() < 4000); /* it goes on for ever */
        Group &g = groups[group];
        asked += std::to_string(group) + "." + std::to_string(node) + " ";
        latest = time;
        if (g.silent.count(node)) {
            time += 100;
            return {Reply::Silence, "", -1};
        }
        time += 10;
        if (r.version != table.version)
            return {Reply::OldPlacement, "", -1};
        CHECK_EQ(group, home(r.key));
        if (node != g.leader)
            return {Reply::NotLeader, "", g.names.count(node) ? g.names[node] : g.leader};
        auto known = g.last.find(r.client);
        if (known == g.last.end() || known->second.first != r.number) {
            if (r.write) {
                g.data[r.key] = r.value;
                g.writes++;
            }
            g.last[r.client] = {r.number, g.data[r.key]};
        }
        if (g.forgetful && r.write) {
            g.forgetful = false;
            time += 90;
            return {Reply::Silence, "", -1};
        }
        return {Reply::Done, g.last[r.client].second, -1};
    }
    int now() override { return time; }
    std::string since()
    {
        std::string s = asked;
        asked.clear();
        return s;
    }
};
static Town two() { return Town(2, {{"", 0}, {"m", 1}}); }
static const int later = 1000000;

TEST(a_key_goes_to_the_group_of_its_range)
{
    Town t(3, {{"", 2}, {"b", 0}, {"m", 1}});
    Router r(t, 3);
    int number = 0;
    for (auto [key, group] : std::vector<std::pair<std::string, int>>{
             {"", 2}, {"a", 2}, {"azz", 2}, {"b", 0}, {"kiwi", 0}, {"lzz", 0}, {"m", 1}, {"zoo", 1}}) {
        CHECK(r.put(1, ++number, key, "v", later) == "v");
        CHECK_EQ(t.since(), std::to_string(group) + ".0 ");
    }
}
TEST(what_was_written_is_read_again)
{
    Town t = two();
    Router r(t, 3);
    CHECK(r.put(1, 1, "apple", "red", later) == "red");
    CHECK(r.put(2, 1, "pear", "green", later) == "green");
    CHECK(r.get(3, 1, "apple", later) == "red");
    CHECK(r.get(3, 2, "pear", later) == "green");
}
TEST(the_directory_is_asked_once)
{
    Town t = two();
    Router r(t, 3);
    for (int i = 1; i <= 20; i++)
        r.put(1, i, i % 2 ? "a" : "z", "v", later);
    CHECK_EQ(t.directory, 1);
}
TEST(whoever_is_not_the_leader_names_it_and_it_is_remembered)
{
    Town t = two();
    t.groups[0].leader = 2;
    Router r(t, 3);
    CHECK(r.put(1, 1, "a", "v", later) == "v");
    CHECK_EQ(t.since(), "0.0 0.2 ");
    r.put(1, 2, "b", "v", later);
    r.get(1, 3, "a", later);
    CHECK_EQ(t.since(), "0.2 0.2 ");
}
TEST(without_a_name_it_tries_the_next_and_comes_round)
{
    Town t = two();
    Router r(t, 3);
    t.groups[0].leader = 2;
    r.put(1, 1, "a", "v", later);
    t.since();
    t.groups[0].leader = 1;
    t.groups[0].names = {{0, -1}, {2, -1}};
    CHECK(r.put(1, 2, "a", "w", later) == "w");
    CHECK_EQ(t.since(), "0.2 0.0 0.1 ");
}
TEST(a_new_leader_in_one_group_leaves_the_other_alone)
{
    Town t = two();
    t.groups[0].leader = 1;
    t.groups[1].leader = 2;
    Router r(t, 3);
    r.put(1, 1, "a", "v", later);
    r.put(1, 2, "z", "v", later);
    CHECK_EQ(t.since(), "0.0 0.1 1.0 1.2 ");
    t.groups[0].leader = 0;
    r.put(1, 3, "a", "v", later);
    r.put(1, 4, "z", "v", later);
    r.put(1, 5, "a", "v", later);
    CHECK_EQ(t.since(), "0.1 0.0 1.2 0.0 ");
}
TEST(a_write_whose_answer_was_lost_is_not_done_twice)
{
    Town t = two();
    Router r(t, 3);
    t.groups[0].forgetful = true;
    CHECK(r.put(7, 3, "a", "v", later) == "v");
    CHECK_EQ(t.groups[0].writes, 1);
    CHECK_EQ(t.groups[0].last[7].first, 3);
    CHECK(r.put(7, 4, "a", "w", later) == "w");
    CHECK_EQ(t.groups[0].writes, 2);
}
TEST(an_old_placement_leads_to_the_directory_and_then_to_the_new_group)
{
    Town t(2, {{"", 0}, {"h", 0}, {"m", 1}});
    t.groups[1].leader = 1;
    Router r(t, 3);
    r.put(1, 1, "kiwi", "v", later);
    r.put(1, 2, "pear", "v", later);
    t.since();
    t.table = {2, {{"", 0}, {"h", 1}, {"m", 1}}}; /* kiwi has moved */
    CHECK(r.put(1, 3, "kiwi", "w", later) == "w");
    CHECK_EQ(t.since(), "0.0 1.1 ");
    CHECK(t.groups[1].data["kiwi"] == "w");
    CHECK(t.groups[0].data["kiwi"] == "v");
    CHECK_EQ(t.directory, 2);
    r.put(1, 4, "apple", "v", later); /* the others are where they were */
    CHECK_EQ(t.since(), "0.0 ");
    CHECK_EQ(t.directory, 2);
}
TEST(nothing_is_sent_at_the_deadline_or_later)
{
    Town t = two();
    t.groups[0].silent = {0, 1, 2};
    Router r(t, 3);
    CHECK(!r.put(1, 1, "a", "v", 350)); /* the directory until 50, and then three times 100 */
    CHECK_EQ(t.since(), "0.0 0.1 0.2 ");
    CHECK_EQ(t.latest, 250);
    CHECK(!r.put(1, 2, "a", "v", t.now()));
    CHECK(!r.get(1, 3, "a", 0));
    CHECK_EQ(t.since(), "");
}
TEST(an_answer_that_comes_after_the_deadline_counts)
{
    Town t = two();
    Router r(t, 3);
    r.put(1, 1, "a", "v", later);
    CHECK(r.put(1, 2, "a", "w", t.now() + 5) == "w");
}
TEST(two_that_name_each_other_do_not_keep_it_for_ever)
{
    Town t = two();
    t.groups[0].leader = 2;
    t.groups[0].names = {{0, 1}, {1, 0}};
    Router r(t, 3);
    CHECK(!r.put(1, 1, "a", "v", 500));
    CHECK(t.now() < 600);
    CHECK_EQ(t.groups[0].writes, 0);
    t.since();
    CHECK(r.put(1, 2, "z", "v", later) == "v"); /* the other group knows nothing of it */
    CHECK_EQ(t.since(), "1.0 ");
}
TEST(after_an_outage_it_begins_with_the_one_that_answered_last)
{
    Town t = two();
    t.groups[0].leader = 1;
    Router r(t, 3);
    r.put(1, 1, "a", "v", later);
    t.groups[0].silent = {0, 1, 2};
    CHECK(!r.put(1, 2, "a", "w", t.now() + 150));
    t.groups[0].silent = {};
    t.since();
    CHECK(r.put(1, 3, "a", "x", later) == "x");
    CHECK_EQ(t.since(), "0.1 ");
}
