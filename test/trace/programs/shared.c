// Memory that others fill: files that are mapped, pages shared with a child, the break, and pages opened later.
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

struct node { long size; struct node *next; };

/** What a child changes must come while its parent waits, or each run would see it at another line. */
static void until_it_waits(int parent) {
    char path[32], about[512] = "";
    snprintf(path, sizeof path, "/proc/%d/stat", parent);
    while (!strstr(about, ") S ")) {
        int fd = open(path, O_RDONLY);
        about[read(fd, about, sizeof about - 1)] = 0;
        close(fd);
    }
}

int main(void) {
    char name[] = "/tmp/ocsr-maps-XXXXXX";
    int fd = mkstemp(name);
    unlink(name);
    write(fd, "mapped bytes\n", 13);
    const char *map = mmap(NULL, 13, PROT_READ, MAP_PRIVATE, fd, 0);
    char first = map[0];
    char *both = mmap(NULL, 13, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    both[0] = 'M';
    pwrite(fd, "B", 1, 7);
    first = both[7];
    int *count = mmap(NULL, sizeof *count, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    if (fork() == 0) {
        until_it_waits(getppid());
        *count = 5;
        both[1] = 'A';
        _exit(0);
    }
    wait(NULL);
    first = both[1];
    int seen = *count;

    char *old = sbrk(4096);
    struct node *n = (struct node *)old;
    n->size = 32;
    n->next = (struct node *)(old + 32);
    n->next->size = 7;
    n->next->next = NULL;
    char *more = sbrk(4096);
    struct node *edge = (struct node *)(more - 8);
    edge->size = 1;
    edge->next = n;
    sbrk(-4096);

    char *held = mmap(NULL, 1 << 20, PROT_NONE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    mprotect(held, 4096, PROT_READ | PROT_WRITE);
    held[0] = 'h';
    held[1] = '\0';
    printf("%c %d %s %ld\n", first, seen, held, n->size);
    return seen - 5;
}
