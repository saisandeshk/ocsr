#include "check.h"
#include <dirent.h>
#include <sys/stat.h>
#include <sys/syscall.h>

bool copy_buffered(const char *from, const char *to);
bool copy_mapped(const char *from, const char *to);

/* These stand in for the functions of the system. `most` is how many bytes they move in one call, and `room` how many
   still fit on the disk. No limit is -1. */
static long most = -1, room = -1, reads, writes;
ssize_t read(int fd, void *to, size_t n)
{
    reads++; if (most >= 0 && n > (size_t)most) n = (size_t)most;
    return syscall(SYS_read, fd, to, n);
}
ssize_t write(int fd, const void *from, size_t n)
{
    writes++; if (most >= 0 && n > (size_t)most) n = (size_t)most;
    if (room == 0) { errno = ENOSPC; return -1; }
    if (room > 0 && n > (size_t)room) n = (size_t)room;
    ssize_t done = syscall(SYS_write, fd, from, n); if (room > 0 && done > 0) room -= done; return done;
}

static bool (*const ways[])(const char *, const char *) = { copy_buffered, copy_mapped };
static char folder[] = "/tmp/ocsr-copy-XXXXXX";
static void tidy_up(void)
{
    char at[600]; DIR *d = opendir(folder); if (!d) return;
    for (struct dirent *e; (e = readdir(d));) { snprintf(at, sizeof at, "%s/%s", folder, e->d_name); if (e->d_name[0] != '.') remove(at); }
    closedir(d); rmdir(folder);
}
/* Begins a test in a folder of its own, which is gone after it. */
static void begin(void)
{
    if (!mkdtemp(folder)) abort();
    pid_t test = fork(); /* the one that waits here tidies up, also after a crash */
    if (test) { int status; waitpid(test, &status, 0); tidy_up(); if (WIFSIGNALED(status)) { signal(WTERMSIG(status), SIG_DFL); raise(WTERMSIG(status)); } _exit(WEXITSTATUS(status)); }
    prctl(PR_SET_PDEATHSIG, SIGKILL); if (chdir(folder)) abort();
}
static unsigned char pattern(size_t i) { return (unsigned char)(i * 7 + i / 251 + i / 65536); }
static void make(const char *name, size_t size)
{
    FILE *f = fopen(name, "wb"); if (!f) abort();
    for (size_t i = 0; i < size; i++) putc(pattern(i), f);
    fclose(f);
}
static long size_of(const char *name) { struct stat s; return stat(name, &s) < 0 ? -1 : (long)s.st_size; }
/* The number of the first byte that is not as `make` has written it, or -1. */
static long first_wrong_byte(const char *name)
{
    FILE *f = fopen(name, "rb"); if (!f) return 0;
    long at = 0, wrong = -1; for (int c; wrong < 0 && (c = getc(f)) != EOF; at++) if (c != pattern((size_t)at)) wrong = at;
    fclose(f); return wrong;
}
/* A file of this size is copied by one way into "copy", and compared. */
static void copies(int way, long size)
{
    make("original", (size_t)size); remove("copy");
    CHECK(ways[way]("original", "copy"));
    CHECK_EQ(size_of("copy"), size); CHECK_EQ(first_wrong_byte("copy"), -1); CHECK_EQ(size_of("original"), size);
}

TEST(buffered_copies_a_small_file) { begin(); copies(0, 12); }
TEST(buffered_copies_an_empty_file) { begin(); copies(0, 0); }
TEST(buffered_copies_a_page_and_one_byte_less_and_more) { begin(); long page = sysconf(_SC_PAGESIZE); copies(0, page); copies(0, page - 1); copies(0, page + 1); }
TEST(buffered_copies_files_that_do_not_fit_into_a_buffer) { begin(); copies(0, 65535); copies(0, 65536); copies(0, 65537); copies(0, 3000001); }
TEST(buffered_goes_on_when_read_and_write_move_little) { begin(); most = 1000; copies(0, 70001); most = 1; copies(0, 5000); }

TEST(mapped_copies_a_small_file) { begin(); copies(1, 12); }
TEST(mapped_copies_an_empty_file) { begin(); copies(1, 0); }
TEST(mapped_copies_a_page_and_one_byte_less_and_more) { begin(); long page = sysconf(_SC_PAGESIZE); copies(1, page); copies(1, page - 1); copies(1, page + 1); }
TEST(mapped_copies_a_large_file) { begin(); copies(1, 3000001); }
TEST(mapped_goes_on_when_write_moves_little) { begin(); most = 1000; copies(1, 70001); most = 1; copies(1, 5000); }
TEST(mapped_never_reads) { begin(); make("original", 9000); long before = reads; CHECK(copy_mapped("original", "copy")); CHECK_EQ(reads - before, 0); }

TEST(a_file_that_is_there_already_stays_as_it_is)
{
    begin(); make("original", 100); make("copy", 7000);
    for (int way = 0; way < 2; way++) { CHECK(ways[way]("original", way ? "new" : "newer")); CHECK(!ways[way]("original", "copy")); CHECK_EQ(size_of("copy"), 7000); CHECK_EQ(first_wrong_byte("copy"), -1); }
}
TEST(a_file_is_not_copied_onto_itself)
{
    begin(); make("original", 7000);
    for (int way = 0; way < 2; way++) { CHECK(ways[way]("original", way ? "new" : "newer")); CHECK(!ways[way]("original", "original")); CHECK_EQ(size_of("original"), 7000); CHECK_EQ(first_wrong_byte("original"), -1); }
}
TEST(without_an_original_there_is_no_copy)
{
    begin(); if (mkdir("folder", 0700)) abort();
    for (int way = 0; way < 2; way++) for (int i = 0; i < 2; i++) {
        make("something", 5); CHECK(ways[way]("something", "copy")); remove("copy");
        CHECK(!ways[way](i ? "folder" : "nothing", "copy")); CHECK_EQ(size_of("copy"), -1);
    }
    rmdir("folder");
}
/* A copy that is written through a mapping as well never meets the full disk that is played here. */
static bool uses_write(int way) { long before = writes; room = -1; CHECK(ways[way]("original", "probe")); remove("probe"); return writes > before; }
TEST(a_full_disk_leaves_no_half_copy_behind)
{
    begin(); make("original", 100000);
    for (int way = 0; way < 2; way++) if (uses_write(way)) {
        room = 70000; CHECK(!ways[way]("original", "copy")); CHECK_EQ(size_of("copy"), -1);
        room = 0; CHECK(!ways[way]("original", "copy")); CHECK_EQ(size_of("copy"), -1);
        room = 100000; CHECK(ways[way]("original", "copy")); CHECK_EQ(size_of("copy"), 100000); remove("copy");
    }
}
static int mappings(void) { FILE *f = fopen("/proc/self/maps", "r"); int n = 0; for (int c; (c = getc(f)) != EOF;) n += c == '\n'; fclose(f); return n; }
TEST(nothing_stays_open_or_mapped)
{
    begin(); make("original", 100000); make("other", 3);
    int before = dup(0), maps = mappings(); close(before);
    for (int i = 0; i < 40; i++) for (int way = 0; way < 2; way++) {
        CHECK(ways[way]("original", "copy")); CHECK(!ways[way]("original", "other")); CHECK(!ways[way]("nothing", "new")); remove("copy");
        if (uses_write(way)) { room = 5000; CHECK(!ways[way]("original", "copy")); room = -1; }
    }
    int after = dup(0); CHECK_EQ(after, before); CHECK(mappings() - maps < 5);
}
