#include "check.h"

int run_pipe(char **first, char **second);

/* Runs two commands of the shell with run_pipe. */
static int join(const char *first, const char *second)
{
    signal(SIGPIPE, SIG_DFL);
    char *a[] = { "sh", "-c", (char *)first, NULL }, *b[] = { "sh", "-c", (char *)second, NULL };
    return run_pipe(a, b);
}
static char *get(const char *name)
{
    static char text[4096]; FILE *f = fopen(name, "r"); if (!f) return NULL;
    text[fread(text, 1, sizeof text - 1, f)] = 0; fclose(f); return text;
}

TEST(what_the_first_writes_the_second_reads)
{
    CHECK_EQ(join("echo one two", "cat > out.txt"), 0);
    CHECK_STR(get("out.txt"), "one two\n");
}
TEST(the_second_reads_the_end_when_the_first_is_done)
{
    join("echo a; sleep 0.1; echo b", "wc -l > out.txt");
    CHECK_STR(get("out.txt"), "2\n");
}
TEST(more_than_the_pipe_can_hold)
{
    join("head -c 5000000 /dev/zero", "wc -c > out.txt");
    CHECK_STR(get("out.txt"), "5000000\n");
}
TEST(both_run_at_the_same_time)
{
    /* The first goes on only after the second has read its line. */
    remove("seen");
    join("echo go; while [ ! -e seen ]; do sleep 0.01; done; echo on", "read a; touch seen; read b; echo $a $b > out.txt");
    CHECK_STR(get("out.txt"), "go on\n");
}
TEST(a_first_that_never_ends_stops_when_nobody_reads)
{
    char *yes[] = { "yes", NULL }, *one[] = { "sh", "-c", "head -n 1 > out.txt", NULL };
    signal(SIGPIPE, SIG_DFL);
    run_pipe(yes, one);
    CHECK_STR(get("out.txt"), "y\n");
}
TEST(the_status_is_the_one_of_the_second)
{
    CHECK_EQ(join("exit 3", "exit 5"), 5);
    CHECK_EQ(join("exit 3", "exit 0"), 0);
    CHECK_EQ(join("true", "kill -TERM $$"), 128 + 15);
}
TEST(it_waits_for_the_first_too)
{
    remove("done");
    join("sleep 0.2; touch done", "true");
    CHECK(access("done", F_OK) == 0);
    CHECK(waitpid(-1, NULL, WNOHANG) == -1 && errno == ECHILD); /* no child is left */
}
TEST(a_first_program_that_does_not_exist)
{
    char *nothing[] = { "no-such-program", NULL }, *count[] = { "sh", "-c", "wc -c > out.txt", NULL };
    CHECK_EQ(run_pipe(nothing, count), 0);
    CHECK_STR(get("out.txt"), "0\n");
}
TEST(a_second_program_that_does_not_exist)
{
    char *say[] = { "true", NULL }, *nothing[] = { "no-such-program", NULL };
    CHECK_EQ(run_pipe(say, nothing), 127);
}
TEST(no_program_keeps_an_end_it_does_not_use)
{
    const char *look = "for n in 3 4 5 6 7 8 9; do if { true >&$n; } 2>/dev/null; then echo $n; fi; done";
    char first[300], second[300];
    snprintf(first, sizeof first, "exec > first.txt; %s", look);
    snprintf(second, sizeof second, "exec > second.txt; %s", look);
    join(first, second);
    CHECK_STR(get("first.txt"), "");
    CHECK_STR(get("second.txt"), "");
}
TEST(no_descriptor_stays_open_after_many_pipes)
{
    int before = dup(2); close(before);
    for (int i = 0; i < 20; i++) join("true", "true");
    int after = dup(2); close(after);
    CHECK_EQ(after, before);
}
