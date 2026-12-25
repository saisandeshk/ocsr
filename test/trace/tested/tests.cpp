// What the tests of an exercise are to the time machine: code that is not the reader's, with a malloc of its own.
#define main your_main
#include YOURS
#undef main
#include "check.h"
#include "heap.h"

static int triple(int n) { return 3 * n; }

static void shelve(int n)
{
    Shelf s("a shelf with a name that needs room of its own");
    s.add(n);
    s.add(n + 1);
    CHECK_EQ(s.count, 2 * n + 2);
}

TEST(everything)
{
    int three[3] = { 1, 2, 3 };
    long sum = 0;
    std::vector<int> got = many(3, &sum);
    CHECK_EQ(got.size(), 3);
    Ends e = ends(three, 3);
    CHECK_EQ(e.first, 2);
    CHECK_EQ(each(three, 3, triple), 18);
    shelve(4);
    shelve(5);
    char *l = label("label");
    CHECK_STR(l, "Label!");
    free(l);
}
