#define _DEFAULT_SOURCE
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

enum { PAGES = 4 };

struct views {
    char child[PAGES + 1], parent[PAGES + 1];
};

static void look(const char *pages, size_t page, char *to)
{
    for (int i = 0; i < PAGES; i++) {
        to[i] = pages[i * page];
    }
    to[PAGES] = '\0';
}

/* Waits for the request, writes pages 0 and 2, and replies with what it sees. */
static int child(char *pages, size_t page, int request, int reply)
{
    char go, seen[PAGES + 1];
    if (read(request, &go, 1) != 1) {
        return 1;
    }
    pages[0 * page] = 'A';
    pages[2 * page] = 'C';
    look(pages, page, seen);
    return write(reply, seen, sizeof seen) == sizeof seen ? 0 : 1;
}

static void close_all(int fds[4])
{
    for (int i = 2; i < 4; i++) {
        if (fds[i] >= 0) {
            close(fds[i]);
        }
        fds[i] = -1;
    }
}

bool observe(bool shared, struct views *v)
{
    size_t page = (size_t)sysconf(_SC_PAGESIZE);
    int kind = MAP_ANONYMOUS | (shared ? MAP_SHARED : MAP_PRIVATE);
    char *pages = mmap(NULL, PAGES * page, PROT_READ | PROT_WRITE, kind, -1, 0);
    if (pages == MAP_FAILED) {
        return false;
    }
    for (int i = 0; i < PAGES; i++) {
        pages[i * page] = (char)('a' + i);
    }
    int fds[4] = { -1, -1, -1, -1 }, *request = fds, *reply = fds + 2, status = -1;
    pid_t pid = pipe(request) == 0 && pipe(reply) == 0 ? fork() : -1;
    if (pid == 0) {
        close(request[1]);
        close(reply[0]);
        _exit(child(pages, page, request[0], reply[1]));
    }
    bool ok = pid > 0;
    if (ok) {
        close(request[0]);
        close(reply[1]);
        request[0] = reply[1] = -1;
        ok = write(request[1], "!", 1) == 1 && read(reply[0], v->child, sizeof v->child) == sizeof v->child;
        look(pages, page, v->parent); /* the child has written, and both are alive */
    }
    close_all(fds);
    if (pid > 0) {
        ok = waitpid(pid, &status, 0) == pid && status == 0 && ok;
    }
    munmap(pages, PAGES * page);
    return ok;
}

int main(int argc, char **argv)
{
    bool shared = argc == 2 && strcmp(argv[1], "shared") == 0;
    if (argc != 2 || (!shared && strcmp(argv[1], "private") != 0)) {
        fputs("usage: cow private|shared\n", stderr);
        return 2;
    }
    struct views v;
    if (!observe(shared, &v)) {
        perror("cow");
        return 1;
    }
    printf("child %s\nparent %s\n", v.child, v.parent);
    return 0;
}
