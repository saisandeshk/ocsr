#define main your_main
#include YOURS
#undef main
#include "check.h"

#include <algorithm>
#include <climits>
#include <random>
#include <string>

namespace tests {

using Numbers = std::vector<int>;

/* Unless a test says otherwise, a message takes 10 ms, and the client waits 100 ms for an answer. */
const Way open_way = {};

Way that_loses(std::set<int> numbers)
{
    Way w;
    w.lost = numbers;
    return w;
}

Way that_delays(std::map<int, int> numbers)
{
    Way w;
    w.late = numbers;
    return w;
}

Way that_is_cut(int from, int until)
{
    Way w;
    w.cut = {from, until};
    return w;
}

Way that_holds(int from, int until)
{
    Way w;
    w.held = {from, until};
    return w;
}

Policy at_most(int attempts)
{
    Policy p;
    p.attempts = attempts;
    return p;
}

/* What the client can know: its requests, the answers, and the time. */
std::string seen_by_client(const Report &r)
{
    std::string s;
    for (const Operation &o : r.client) {
        s += "sent";
        for (int t : o.sent)
            s += " " + std::to_string(t);
        s += o.answer ? ", answer " + std::to_string(*o.answer) : std::string(", unknown");
        s += " at " + std::to_string(o.over) + "\n";
    }
    return s;
}

TEST(when_nothing_goes_wrong_one_request_is_enough)
{
    Report r = simulate({3}, open_way, open_way, Policy{});
    CHECK_EQ(seen_by_client(r), "sent 0, answer 3 at 20\n");
    CHECK_EQ(r.arrived, 1);
    CHECK_EQ(r.committed, (Numbers{1}));
    CHECK_EQ(r.value, 3);
}

TEST(the_next_operation_begins_when_one_is_over)
{
    Report r = simulate({3, 4, -2}, open_way, open_way, Policy{});
    CHECK_EQ(seen_by_client(r), "sent 0, answer 3 at 20\n"
                                "sent 20, answer 7 at 40\n"
                                "sent 40, answer 5 at 60\n");
    CHECK_EQ(r.committed, (Numbers{1, 2, 3}));
    CHECK_EQ(r.value, 5);
}

TEST(a_lost_request_is_sent_again_after_the_timeout)
{
    Report r = simulate({3}, that_loses({1}), open_way, Policy{});
    CHECK_EQ(seen_by_client(r), "sent 0 100, answer 3 at 120\n");
    CHECK_EQ(r.arrived, 1);
    CHECK_EQ(r.committed, (Numbers{1}));
}

TEST(a_lost_reply_does_not_add_twice)
{
    Report r = simulate({3}, open_way, that_loses({1}), Policy{});
    CHECK_EQ(r.arrived, 2);
    CHECK_EQ(r.committed, (Numbers{1}));
    CHECK_EQ(r.value, 3);
    CHECK_EQ(seen_by_client(r), "sent 0 100, answer 3 at 120\n");
}

TEST(a_lost_request_and_a_lost_reply_look_the_same_to_the_client)
{
    Report request = simulate({3, 4}, that_loses({1}), open_way, Policy{});
    Report reply = simulate({3, 4}, open_way, that_loses({1}), Policy{});
    CHECK_EQ(seen_by_client(request), seen_by_client(reply));
    CHECK_EQ(request.arrived, 2);
    CHECK_EQ(reply.arrived, 3);
}

TEST(messages_are_counted_through_all_operations)
{
    Report r = simulate({3, 4}, that_loses({2}), that_loses({2}), Policy{});
    CHECK_EQ(seen_by_client(r), "sent 0, answer 3 at 20\n"
                                "sent 20 120 220, answer 7 at 240\n");
    CHECK_EQ(r.arrived, 3);
    CHECK_EQ(r.value, 7);
}

TEST(it_gives_up_after_the_last_attempt)
{
    Report r = simulate({3}, that_loses({1, 2, 3, 4}), open_way, at_most(3));
    CHECK_EQ(seen_by_client(r), "sent 0 100 200, unknown at 300\n");
    CHECK_EQ(r.arrived, 0);
    CHECK_EQ(r.committed, (Numbers{}));
}

TEST(with_one_direction_cut_the_client_knows_no_more_than_with_the_other)
{
    Report there = simulate({3}, that_is_cut(0, INT_MAX), open_way, at_most(3));
    Report back = simulate({3}, open_way, that_is_cut(0, INT_MAX), at_most(3));
    CHECK_EQ(seen_by_client(there), "sent 0 100 200, unknown at 300\n");
    CHECK_EQ(seen_by_client(back), "sent 0 100 200, unknown at 300\n");
    CHECK_EQ(there.arrived, 0);
    CHECK_EQ(there.value, 0);
    CHECK_EQ(back.arrived, 3);
    CHECK_EQ(back.value, 3);
}

TEST(a_cut_loses_what_is_sent_while_it_lasts)
{
    /* Requests leave at 0, 100 and 200. */
    Report r = simulate({3}, that_is_cut(0, 200), open_way, Policy{});
    CHECK_EQ(seen_by_client(r), "sent 0 100 200, answer 3 at 220\n");
    CHECK_EQ(r.arrived, 1);
    /* The answers leave at 10 and 110. The first is on its way already when the cut begins. */
    r = simulate({3}, open_way, that_is_cut(15, 1000), Policy{});
    CHECK_EQ(seen_by_client(r), "sent 0, answer 3 at 20\n");
}

TEST(a_late_answer_to_the_first_request_is_an_answer)
{
    Report r = simulate({3}, open_way, that_delays({{1, 95}, {2, 500}}), Policy{});
    CHECK_EQ(seen_by_client(r), "sent 0 100, answer 3 at 105\n");
    CHECK_EQ(r.arrived, 2);
    CHECK_EQ(r.committed, (Numbers{1}));
}

TEST(an_answer_that_comes_during_a_pause_ends_it)
{
    Policy p;
    p.pause = 200;
    Report r = simulate({3, 4}, open_way, that_delays({{1, 150}}), p);
    CHECK_EQ(seen_by_client(r), "sent 0, answer 3 at 160\n"
                                "sent 160, answer 7 at 180\n");
}

TEST(a_late_answer_is_not_taken_for_the_next_operation)
{
    /* The client gives up operation 1 at 100. Its answer arrives at 110, that of operation 2 at 120. */
    Report r = simulate({3, 4}, open_way, that_delays({{1, 100}}), at_most(1));
    CHECK_EQ(seen_by_client(r), "sent 0, unknown at 100\n"
                                "sent 100, answer 7 at 120\n");
}

TEST(an_operation_can_be_done_after_the_client_gave_up)
{
    Report r = simulate({3}, that_delays({{1, 500}}), open_way, at_most(1));
    CHECK_EQ(seen_by_client(r), "sent 0, unknown at 100\n");
    CHECK_EQ(r.arrived, 1);
    CHECK_EQ(r.value, 3);
}

TEST(a_late_request_is_done_after_the_operation_that_follows_it)
{
    Report r = simulate({3, 4}, that_delays({{1, 500}, {2, 600}}), open_way, at_most(2));
    /* Operation 1 arrives at 500 and 700, operation 2 at 210. */
    CHECK_EQ(seen_by_client(r), "sent 0 100, unknown at 200\n"
                                "sent 200, answer 4 at 220\n");
    CHECK_EQ(r.arrived, 3);
    CHECK_EQ(r.committed, (Numbers{2, 1}));
    CHECK_EQ(r.value, 7);
}

TEST(what_is_held_arrives_after_the_pause_in_order)
{
    /* Each operation sends two requests. All four leave at 1000. */
    Report r = simulate({3, 4}, that_holds(0, 1000), open_way, at_most(2));
    CHECK_EQ(seen_by_client(r), "sent 0 100, unknown at 200\n"
                                "sent 200 300, unknown at 400\n");
    CHECK_EQ(r.arrived, 4);
    CHECK_EQ(r.committed, (Numbers{1, 2}));
}

TEST(pauses_double_up_to_the_longest)
{
    Policy p = at_most(6);
    p.pause = 50;
    p.longest = 300;
    Report r = simulate({3}, that_is_cut(0, INT_MAX), open_way, p);
    /* Between the requests lie 100 ms of waiting and pauses of 50, 100, 200, 300 and 300 ms. */
    CHECK_EQ(seen_by_client(r), "sent 0 150 350 650 1050 1450, unknown at 1550\n");
}

TEST(every_operation_begins_with_the_short_pause)
{
    Policy p = at_most(3);
    p.pause = 50;
    Report r = simulate({3, 4}, that_is_cut(0, INT_MAX), open_way, p);
    CHECK_EQ(seen_by_client(r), "sent 0 150 350, unknown at 450\n"
                                "sent 450 600 800, unknown at 900\n");
}

TEST(growing_pauses_spare_a_service_that_does_not_answer)
{
    Policy at_once = at_most(100), spaced = at_most(100);
    spaced.pause = 100;
    Way back = that_holds(0, 2995); /* so the first answer arrives at 3005 */
    Report many = simulate({3}, open_way, back, at_once), few = simulate({3}, open_way, back, spaced);
    CHECK_EQ(many.client[0].sent.size(), 31);
    CHECK_EQ(few.client[0].sent, (Numbers{0, 200, 500, 1000, 1900}));
    CHECK_EQ(many.client[0].over, 3005);
    CHECK_EQ(few.client[0].over, 3005);
    CHECK_EQ(many.arrived, 31);
    CHECK_EQ(many.value, 3);
}

TEST(the_budget_ends_a_wait)
{
    Policy p;
    p.budget = 250;
    Report r = simulate({3, 4}, that_loses({1, 2, 3}), open_way, p);
    CHECK_EQ(seen_by_client(r), "sent 0 100 200, unknown at 250\n"
                                "sent 250, answer 4 at 270\n");
}

TEST(the_budget_ends_a_pause)
{
    Policy p;
    p.pause = 400;
    p.budget = 250;
    Report r = simulate({3, 4}, that_loses({1}), open_way, p);
    CHECK_EQ(seen_by_client(r), "sent 0, unknown at 250\n"
                                "sent 250, answer 4 at 270\n");
}

TEST(jitter_adds_a_little_to_each_pause)
{
    Policy p = at_most(6);
    p.pause = 50;
    p.jitter = 30;
    const Numbers pauses = {50, 100, 200, 400, 800};
    std::set<int> added;
    for (p.seed = 1; p.seed <= 100; p.seed++) {
        Report r = simulate({3}, that_is_cut(0, INT_MAX), open_way, p);
        const Numbers &sent = r.client[0].sent;
        CHECK_EQ(sent.size(), 6);
        for (int i = 0; i < 5; i++) {
            int more = sent[i + 1] - sent[i] - 100 - pauses[i];
            CHECK(more >= 0);
            CHECK(more <= 30);
            added.insert(more);
        }
    }
    CHECK(added.size() >= 25);
}

TEST(jitter_is_drawn_anew_for_each_pause)
{
    Policy p = at_most(11);
    p.pause = p.longest = 100;
    p.jitter = 1000;
    Report r = simulate({3, 4}, that_is_cut(0, INT_MAX), open_way, p);
    std::set<int> pauses;
    for (const Operation &o : r.client)
        for (int i = 0; i < 10; i++)
            pauses.insert(o.sent[i + 1] - o.sent[i]);
    CHECK(pauses.size() >= 12);
}

TEST(the_same_seed_gives_the_same_run)
{
    Policy p;
    p.pause = 50;
    p.jitter = 1000;
    p.seed = 7;
    std::string first = seen_by_client(simulate({3, 4}, that_is_cut(0, 5000), open_way, p));
    CHECK_EQ(seen_by_client(simulate({3, 4}, that_is_cut(0, 5000), open_way, p)), first);
    p.seed = 8;
    CHECK(seen_by_client(simulate({3, 4}, that_is_cut(0, 5000), open_way, p)) != first);
}

/* Any run, whatever happens on the way: what must hold between what the client knows and what the service did. */
TEST(an_answer_is_always_true_and_nothing_is_done_twice)
{
    std::mt19937 dice(3);
    auto draw = [&](int most) { return static_cast<int>(dice() % (most + 1)); };
    int unknown_but_done = 0, unknown_and_not_done = 0;
    for (int run = 0; run < 500; run++) {
        Way ways[2];
        for (Way &w : ways) {
            for (int i = 1; i <= 30; i++)
                if (draw(3) == 0)
                    w.lost.insert(i);
                else if (draw(3) == 0)
                    w.late[i] = draw(700);
            w.cut.until = (w.cut.from = draw(1000)) + draw(300);
            w.held.until = (w.held.from = draw(1000)) + draw(300);
        }
        Policy p = at_most(1 + draw(3));
        p.pause = draw(100);
        p.jitter = draw(50);
        p.seed = run;
        Numbers amounts;
        for (int i = 0; i < 8; i++)
            amounts.push_back(1 << i); /* so that a value tells what is in it */

        Report r = simulate(amounts, ways[0], ways[1], p);
        CHECK_EQ(r.client.size(), amounts.size());
        int done = 0, sent = 0;
        std::map<int, int> value_after;
        for (int id : r.committed) {
            CHECK(id >= 1);
            CHECK(id <= 8);
            CHECK((done & amounts[id - 1]) == 0); /* not done before */
            value_after[id] = done += amounts[id - 1];
        }
        CHECK_EQ(r.value, done);
        for (int id = 1; id <= 8; id++) {
            const Operation &o = r.client[id - 1];
            sent += static_cast<int>(o.sent.size());
            CHECK(o.sent.size() >= 1);
            CHECK(static_cast<int>(o.sent.size()) <= p.attempts);
            if (o.answer) {
                CHECK(value_after.count(id) == 1);
                CHECK_EQ(*o.answer, value_after[id]);
            } else {
                CHECK_EQ(o.sent.size(), p.attempts);
                CHECK_EQ(o.over, o.sent.back() + 100);
                ++(value_after.count(id) ? unknown_but_done : unknown_and_not_done);
            }
        }
        CHECK(r.arrived <= sent);
    }
    CHECK(unknown_but_done > 0);
    CHECK(unknown_and_not_done > 0);
}

} // namespace tests
