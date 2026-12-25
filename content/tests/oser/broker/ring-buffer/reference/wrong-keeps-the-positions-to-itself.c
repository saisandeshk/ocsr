#include <errno.h>
#include <fcntl.h>
#include <semaphore.h>
#include <signal.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

/* What lies in the shared memory. Each position belongs to one side, so no lock is needed: free + full + the events that
   are being written or read right now is always the number of slots. */
struct ring {
    sem_t free;  /* slots that the writer may fill */
    sem_t full;  /* events that the reader may take */
    uint32_t slots;
    uint32_t write_at, read_at; /* the next slot of each side */
    long events[];
};

static volatile sig_atomic_t stop, asked;

static void note(int signal)
{
    if (signal == SIGTERM)
        stop = 1;
    else
        asked = 1;
}

static int failed(const char *what)
{
    fprintf(stderr, "ring: ");
    perror(what);
    return 1;
}

static int make(const char *name, const char *number)
{
    char *end;
    const long slots = strtol(number, &end, 10);
    if (end == number || *end || slots < 1 || slots > 1000) {
        fprintf(stderr, "ring: a ring has 1 to 1000 slots\n");
        return 1;
    }
    const int fd = shm_open(name, O_RDWR | O_CREAT | O_EXCL, 0600);
    if (fd < 0)
        return failed(name);
    const size_t size = sizeof(struct ring) + (size_t)slots * sizeof(long);
    struct ring *ring = MAP_FAILED;
    if (ftruncate(fd, (off_t)size) == 0) /* now it is full of zeros, and so are the positions */
        ring = mmap(NULL, size, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (ring == MAP_FAILED || sem_init(&ring->free, 1, (unsigned)slots) < 0 || sem_init(&ring->full, 1, 0) < 0) {
        shm_unlink(name);
        return failed(name);
    }
    ring->slots = (uint32_t)slots;
    return 0;
}

static struct ring *open_ring(const char *name)
{
    const int fd = shm_open(name, O_RDWR, 0);
    struct stat about;
    if (fd < 0 || fstat(fd, &about) < 0)
        return NULL;
    void *ring = mmap(NULL, (size_t)about.st_size, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    close(fd);
    return ring == MAP_FAILED ? NULL : ring;
}

/* Takes a unit, and waits for one if there is none. An interrupted wait has taken nothing. False: the program should end,
   and it has no unit. (A signal between the look at `stop` and the wait is noticed only after the wait.) */
static bool take(sem_t *units)
{
    while (!stop) {
        if (sem_wait(units) == 0)
            return true;
        if (errno != EINTR)
            exit(failed("sem_wait"));
        if (asked) {
            asked = 0;
            printf("waiting\n");
        }
    }
    return false;
}

static int write_events(struct ring *ring, long first, long last)
{
    for (long event = first; event <= last; event++) {
        if (!take(&ring->free))
            return 0;
        ring->events[ring->write_at] = event;
        ring->write_at = (ring->write_at + 1) % ring->slots;
        sem_post(&ring->full); /* only now can the reader see it */
        printf("wrote %ld\n", event);
    }
    return 0;
}

static int read_events(struct ring *ring, long count)
{
    for (; count > 0; count--) {
        if (!take(&ring->full))
            return 0;
        const long event = ring->events[ring->read_at];
        ring->read_at = (ring->read_at + 1) % ring->slots;
        sem_post(&ring->free); /* only now can the writer use the slot again */
        printf("%ld\n", event);
    }
    return 0;
}

int main(int argc, char **argv)
{
    setvbuf(stdout, NULL, _IOLBF, 0);
    if (argc == 4 && strcmp(argv[1], "make") == 0)
        return make(argv[2], argv[3]);
    if (argc == 3 && strcmp(argv[1], "remove") == 0)
        return shm_unlink(argv[2]) < 0 ? failed(argv[2]) : 0;

    const bool writes = argc == 5 && strcmp(argv[1], "write") == 0;
    if (!writes && !(argc == 4 && strcmp(argv[1], "read") == 0)) {
        fprintf(stderr, "usage: ring make NAME SLOTS | write NAME FIRST LAST"
                        " | read NAME COUNT | remove NAME\n");
        return 1;
    }
    const struct sigaction action = { .sa_handler = note }; /* without SA_RESTART, so that a signal ends a wait */
    if (sigaction(SIGTERM, &action, NULL) < 0 || sigaction(SIGUSR1, &action, NULL) < 0)
        return failed("signals");
    struct ring *ring = open_ring(argv[2]);
    if (!ring)
        return failed(argv[2]);
    ring->write_at = writes ? 0 : ring->write_at;
    ring->read_at = writes ? ring->read_at : 0;
    return writes ? write_events(ring, atol(argv[3]), atol(argv[4])) : read_events(ring, atol(argv[3]));
}
