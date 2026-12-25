#include "check.h"
#include <dirent.h>
#include <dlfcn.h>
#include <sys/stat.h>

/* What the readdir and closedir of the tests do, and how often. In memory that the program under test shares with us. */
static struct { bool hides_kinds, reuses_memory; int fails_after, reads, open; } *dir;

DIR *opendir(const char *path)
{
    DIR *(*real)(const char *) = dlsym(RTLD_NEXT, "opendir"); DIR *d = real(path);
    if (d) dir->open++;
    return d;
}
int closedir(DIR *d) { int (*real)(DIR *) = dlsym(RTLD_NEXT, "closedir"); dir->open--; return real(d); }
struct dirent *readdir(DIR *d)
{
    static struct dirent only; struct dirent *(*real)(DIR *) = dlsym(RTLD_NEXT, "readdir");
    if (dir->fails_after && ++dir->reads > dir->fails_after) { errno = EIO; return NULL; }
    struct dirent *e = real(d);
    if (!e) return NULL;
    if (dir->hides_kinds) e->d_type = DT_UNKNOWN;
    if (!dir->reuses_memory) return e;
    memset(&only, 'x', sizeof only); only.d_type = e->d_type; only.d_ino = e->d_ino; strcpy(only.d_name, e->d_name);
    return &only;
}

/* The program, started in a process of its own with this directory. What it said is shown when a test fails. */
static struct { char text[1 << 16]; int status; } said;
static void list(const char *path)
{
    fflush(0);
    pid_t p = fork(); int st;
    if (!p) {
        char *args[] = { "list", (char *)path, NULL }; int (*run)(int, char **); *(void **)&run = (void *)your_main;
        if (!freopen("../said", "w", stdout)) abort();
        exit(run(path ? 2 : 1, args));
    }
    waitpid(p, &st, 0); if (WIFSIGNALED(st)) { signal(WTERMSIG(st), SIG_DFL); raise(WTERMSIG(st)); }
    said.status = WEXITSTATUS(st);
    FILE *f = fopen("../said", "r"); said.text[fread(said.text, 1, sizeof said.text - 1, f)] = 0; fclose(f);
    printf("Your program printed:\n%.2000s\n", said.text);
}
static bool has(const char *line)
{
    size_t n = strlen(line);
    for (char *s = said.text; (s = strstr(s, line)); s++) if ((s == said.text || s[-1] == '\n') && s[n] == '\n') return true;
    return false;
}
static int lines(void) { int n = 0; for (char *s = said.text; *s; s++) n += *s == '\n'; return n; }

/* A new directory for each test, and we are in it. */
static void begin(void)
{
    static char name[] = "listXXXXXX";
    if (!mkdtemp(name) || chdir(name)) abort();
    dir = mmap(NULL, sizeof *dir, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
}
static void make(const char *name) { fclose(fopen(name, "w")); }

TEST(a_file_and_a_directory)
{
    begin(); make("notes"); mkdir("src", 0700);
    list(NULL);
    CHECK(has("file notes"));
    CHECK(has("directory src"));
    CHECK_EQ(lines(), 2);
    CHECK_EQ(said.status, 0);
}
TEST(another_directory_by_its_path)
{
    begin(); make("here"); mkdir("src", 0700); make("src/main.c"); mkdir("src/old", 0700); make("src/old/main.c");
    list("src");
    CHECK(has("file main.c"));
    CHECK(has("directory old"));
    CHECK_EQ(lines(), 2);
}
TEST(links_and_other_kinds)
{
    begin(); mkdir("src", 0700); mkfifo("queue", 0600);
    CHECK(symlink("src", "latest") == 0 && symlink("nowhere", "lost") == 0);
    list(NULL);
    CHECK(has("directory src"));
    CHECK(has("link latest"));
    CHECK(has("link lost"));
    CHECK(has("other queue"));
}
TEST(two_thousand_entries)
{
    begin(); char name[32];
    for (int i = 0; i < 2000; i++) { sprintf(name, "entry%d", i); make(name); }
    list(NULL);
    CHECK_EQ(lines(), 2000);
    CHECK(has("file entry0"));
    CHECK(has("file entry1999"));
}
TEST(when_readdir_does_not_know_the_kinds)
{
    begin(); dir->hides_kinds = true;
    mkdir("src", 0700); make("src/main.c"); mkdir("src/old", 0700);
    CHECK(symlink("old", "src/latest") == 0);
    list("src"); /* the names are relative to src, not to where the program runs */
    CHECK(has("file main.c"));
    CHECK(has("directory old"));
    CHECK(has("link latest"));
    CHECK_EQ(lines(), 3);
}
TEST(when_readdir_uses_the_same_memory_for_every_entry)
{
    begin(); dir->reuses_memory = true;
    make("a"); make("b"); mkdir("c", 0700);
    list(NULL);
    CHECK(has("file a"));
    CHECK(has("file b"));
    CHECK(has("directory c"));
}
TEST(a_read_that_fails_is_not_the_end)
{
    begin(); dir->fails_after = 3;
    make("a"); make("b"); make("c"); make("d");
    list(NULL);
    CHECK_EQ(said.status, 1);
}
TEST(the_directory_is_closed_also_after_a_failure)
{
    begin(); make("a"); make("b"); make("c");
    list(NULL);
    CHECK_EQ(dir->open, 0);
    dir->fails_after = 2;
    list(NULL);
    CHECK_EQ(dir->open, 0);
}
