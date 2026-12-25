#include "check.h"
#include <dirent.h>
#include <sys/resource.h>

struct views { char child[5], parent[5]; };
bool observe(bool shared, struct views *v);

static int open_files(void)
{
    DIR *d = opendir("/proc/self/fd");
    CHECK(d != NULL);
    int n = -1; /* the one that is reading the folder */
    for (struct dirent *e; (e = readdir(d));) n += e->d_name[0] != '.';
    closedir(d);
    return n;
}
static struct views seen(bool shared)
{
    struct views v;
    memset(&v, '?', sizeof v);
    CHECK(observe(shared, &v));
    CHECK(memchr(v.child, 0, 5) && memchr(v.parent, 0, 5));
    return v;
}

TEST(the_child_sees_what_it_wrote)
{
    CHECK_STR(seen(false).child, "AbCd");
}
TEST(in_a_private_mapping_the_parent_does_not)
{
    CHECK_STR(seen(false).parent, "abcd");
}
TEST(in_a_shared_mapping_both_see_it)
{
    struct views v = seen(true);
    CHECK_STR(v.child, "AbCd");
    CHECK_STR(v.parent, "AbCd");
}
TEST(every_run_begins_with_new_pages)
{
    for (int i = 0; i < 6; i++) CHECK_STR(seen(i % 2).parent, i % 2 ? "AbCd" : "abcd");
}
TEST(no_child_is_left)
{
    seen(false);
    seen(true);
    CHECK_EQ(waitpid(-1, NULL, WNOHANG), -1); /* nobody to wait for */
    CHECK_EQ(errno, ECHILD);
}
TEST(no_pipe_stays_open)
{
    int before = open_files();
    seen(false);
    seen(true);
    CHECK_EQ(open_files(), before);
}
TEST(when_there_is_no_room_for_a_pipe_nothing_stays_open)
{
    /* The first pipe can be made, the second cannot. */
    int before = open_files();
    int last = dup(0);
    CHECK(last >= 0);
    close(last);
    struct rlimit old, few;
    getrlimit(RLIMIT_NOFILE, &old);
    few = old;
    few.rlim_cur = last + 3;
    setrlimit(RLIMIT_NOFILE, &few);
    struct views v;
    CHECK(!observe(false, &v));
    setrlimit(RLIMIT_NOFILE, &old);
    CHECK_EQ(open_files(), before);
    CHECK_EQ(waitpid(-1, NULL, WNOHANG), -1);
}
