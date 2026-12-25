#include "check.h"
#include <sys/stat.h>
#include <sys/syscall.h>

int redirect(const char *input, const char *output, char **argv);
#define RUN(input, output, ...) redirect(input, output, (char *[]){ __VA_ARGS__, NULL })

static void put(const char *name, const char *text)
{
    FILE *f = fopen(name, "w"); fputs(text, f); fclose(f);
}
static char *get(const char *name)
{
    static char text[4096]; FILE *f = fopen(name, "r"); if (!f) return NULL;
    text[fread(text, 1, sizeof text - 1, f)] = 0; fclose(f); return text;
}
static int free_descriptor(void) { int fd = dup(2); syscall(SYS_close, fd); return fd; }

/* A successful close may change errno. This one can be told to. */
static bool spoils_errno;
int close(int fd) { int r = syscall(SYS_close, fd); if (spoils_errno && !r) errno = EINTR; return r; }

TEST(the_program_reads_one_file_and_writes_the_other)
{
    put("in.txt", "hello\n");
    CHECK_EQ(RUN("in.txt", "out.txt", "cat"), 0);
    CHECK_STR(get("out.txt"), "hello\n");
}
TEST(what_was_in_the_output_file_is_gone)
{
    put("in.txt", "new\n"); put("out.txt", "a much longer text from before\n");
    CHECK_EQ(RUN("in.txt", "out.txt", "cat"), 0);
    CHECK_STR(get("out.txt"), "new\n");
}
TEST(the_status_of_the_program_comes_back)
{
    CHECK_EQ(RUN("/dev/null", "out.txt", "sh", "-c", "exit 7"), 7);
    CHECK_EQ(RUN("/dev/null", "out.txt", "sh", "-c", "kill -KILL $$"), 128 + 9);
    CHECK_EQ(RUN("/dev/null", "out.txt", "no-such-program"), 127);
}
TEST(your_own_input_and_output_stay_where_they_were)
{
    struct stat before[3], after[3];
    for (int fd = 0; fd < 3; fd++) CHECK_EQ(fstat(fd, &before[fd]), 0);
    put("in.txt", "hello\n");
    RUN("in.txt", "out.txt", "cat");
    for (int fd = 0; fd < 3; fd++) {
        CHECK_EQ(fstat(fd, &after[fd]), 0);
        CHECK(after[fd].st_ino == before[fd].st_ino && after[fd].st_dev == before[fd].st_dev);
    }
}
TEST(no_descriptor_stays_open)
{
    int before = free_descriptor();
    RUN("/dev/null", "out.txt", "true"); RUN("/dev/null", "out.txt", "true");
    CHECK_EQ(free_descriptor(), before);
}
TEST(a_missing_input_starts_nothing_and_leaves_the_output_alone)
{
    int before = free_descriptor();
    put("out.txt", "precious\n"); remove("ran");
    CHECK_EQ(RUN("missing.txt", "out.txt", "touch", "ran"), -1);
    CHECK_EQ(errno, ENOENT);
    CHECK_STR(get("out.txt"), "precious\n");
    CHECK(access("ran", F_OK) != 0);
    CHECK_EQ(free_descriptor(), before);
}
TEST(an_output_that_cannot_be_opened_starts_nothing_and_closes_the_input)
{
    int before = free_descriptor();
    remove("ran");
    CHECK_EQ(RUN("/dev/null", "missing/out.txt", "touch", "ran"), -1);
    CHECK_EQ(errno, ENOENT);
    CHECK(access("ran", F_OK) != 0);
    CHECK_EQ(free_descriptor(), before);
}
TEST(the_file_that_failed_is_named_on_standard_error)
{
    int own = dup(2), said = open("said.txt", O_RDWR | O_CREAT | O_TRUNC, 0600);
    dup2(said, 2);
    RUN("/dev/null", "missing/out.txt", "true");
    dup2(own, 2);
    CHECK(strstr(get("said.txt"), "missing/out.txt") != NULL);
}
TEST(errno_still_says_why_after_cleaning_up)
{
    spoils_errno = true;
    CHECK_EQ(RUN("/dev/null", "missing/out.txt", "true"), -1);
    spoils_errno = false;
    CHECK_EQ(errno, ENOENT);
}
TEST(it_works_when_descriptors_0_and_1_were_closed)
{
    put("in.txt", "hello\n"); remove("out.txt");
    syscall(SYS_close, 0); syscall(SYS_close, 1); /* the next two files get exactly these numbers */
    int status = RUN("in.txt", "out.txt", "cat");
    CHECK_EQ(status, 0);
    CHECK_STR(get("out.txt"), "hello\n");
}
