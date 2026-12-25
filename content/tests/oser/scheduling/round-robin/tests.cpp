#define main your_main
#include YOURS
#undef main
#include "check.h"

/* The ids in the order in which they come out. */
static std::vector<int> taken(event_heap &h)
{
    std::vector<int> ids;
    while (!h.empty()) ids.push_back(h.take().id);
    return ids;
}

TEST(what_was_added_comes_out)
{
    event_heap h;
    CHECK(h.empty());
    h.add({ 7, 1 });
    CHECK(!h.empty());
    event e = h.take();
    CHECK_EQ(e.time, 7);
    CHECK_EQ(e.id, 1);
    CHECK(h.empty());
}
TEST(the_earliest_event_comes_first)
{
    event_heap h;
    for (int time : { 5, 3, 8, 1, 9, 2, 7 }) h.add({ time, time });
    CHECK_EQ(taken(h), (std::vector<int>{ 1, 2, 3, 5, 7, 8, 9 }));
}
TEST(of_equally_early_events_the_first_added_comes_first)
{
    event_heap h;
    for (int id = 1; id <= 8; id++) h.add({ 4, id });
    CHECK_EQ(taken(h), (std::vector<int>{ 1, 2, 3, 4, 5, 6, 7, 8 }));
    for (int id : { 6, 5, 4 }) h.add({ 4, id }); /* the order of adding counts, not the id */
    CHECK_EQ(taken(h), (std::vector<int>{ 6, 5, 4 }));
}
TEST(adding_and_taking_can_alternate)
{
    /* A list that is searched from end to end says what is right. */
    event_heap h;
    std::vector<event> all;
    uint32_t random = 1;
    for (int id = 0; id < 5000; id++) {
        random = random * 1103515245 + 12345;
        if ((random >> 16) % 5 < 3 || all.empty()) {
            event e{ int(random >> 20) % 40, id };
            h.add(e);
            all.push_back(e);
        } else {
            size_t first = 0;
            for (size_t i = 1; i < all.size(); i++)
                if (all[i].time < all[first].time) first = i;
            event e = h.take();
            CHECK_EQ(e.time, all[first].time);
            CHECK_EQ(e.id, all[first].id);
            all.erase(all.begin() + first);
        }
        CHECK_EQ(h.empty(), all.empty());
    }
}
TEST_WITHIN(many_events_do_not_make_it_slow, 3)
{
    event_heap h;
    enum { N = 200000 };
    for (int id = 0; id < N; id++) h.add({ (id * 7919LL) % N, id });
    for (int time = 0; time < N; time++) CHECK_EQ(h.take().time, time);
}
