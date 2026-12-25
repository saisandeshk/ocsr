#include "check.h"
#include <sys/resource.h>

struct ring;
size_t ring_size(size_t slots);
void ring_init(struct ring *r, size_t slots);
int ring_put(struct ring *r, int event);
int ring_take(struct ring *r, int *event);

enum { GUARD = 64 };
static int memory = -1; /* the ring as a file, so that it can be mapped a second time */
static size_t whole;

static void *map(void)
{
    void *p = mmap(NULL, whole, PROT_READ | PROT_WRITE, MAP_SHARED, memory, 0);
    CHECK(p != MAP_FAILED);
    return p;
}
/* An empty ring in shared memory that held something else before. Behind it lie bytes that belong to nobody. */
static struct ring *ring(size_t slots)
{
    size_t size = ring_size(slots);
    CHECK(size >= slots * sizeof(int));
    whole = size + GUARD;
    memory = memfd_create("ring", 0);
    CHECK_EQ(ftruncate(memory, whole), 0);
    unsigned char *p = map();
    memset(p, 0xA5, whole);
    ring_init((struct ring *)p, slots);
    return (struct ring *)p;
}
static void guarded(const struct ring *r)
{
    const unsigned char *behind = (const unsigned char *)r + whole - GUARD;
    for (int i = 0; i < GUARD; i++)
        CHECK(behind[i] == 0xA5);
}
static void put(struct ring *r, int event) { CHECK_EQ(ring_put(r, event), 0); }
static int take(struct ring *r)
{
    int event = -1;
    CHECK_EQ(ring_take(r, &event), 0);
    return event;
}

/* What another process tells about itself. */
struct told { int done, result, event; };
static struct told *told(void)
{
    static struct told *t;
    if (!t) t = mmap(NULL, sizeof *t, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    return t;
}
static int is_done(void) { return __atomic_load_n(&told()->done, __ATOMIC_ACQUIRE); }
static void ignore(int number) { (void)number; }

/* Another process that puts (event >= 0) or takes (event < 0) once. Signals interrupt it but do not end it. */
static pid_t other(struct ring *r, int event)
{
    *told() = (struct told){ 0, 0, -1 };
    sigaction(SIGUSR1, &(struct sigaction){ .sa_handler = ignore }, NULL); /* before there is anybody to signal */
    pid_t p = fork();
    if (p) return p;
    prctl(PR_SET_PDEATHSIG, SIGKILL);
    int got = -1, result = event >= 0 ? ring_put(r, event) : ring_take(r, &got);
    told()->result = result, told()->event = got;
    __atomic_store_n(&told()->done, 1, __ATOMIC_RELEASE);
    _exit(0);
}
static void ended(pid_t p)
{
    int status = 0;
    CHECK_EQ(waitpid(p, &status, 0), p);
    CHECK_EQ(status, 0);
}

TEST(events_come_out_in_the_order_in_which_they_went_in)
{
    struct ring *r = ring(3);
    put(r, 1); put(r, 2); put(r, 3);
    CHECK_EQ(take(r), 1);
    CHECK_EQ(take(r), 2);
    CHECK_EQ(take(r), 3);
}
TEST(at_the_end_the_ring_begins_again)
{
    struct ring *r = ring(3);
    for (int i = 0; i < 100; i++) {
        put(r, i); put(r, -i);
        CHECK_EQ(take(r), i);
        CHECK_EQ(take(r), -i);
    }
    guarded(r);
}
TEST(all_slots_can_be_used)
{
    for (size_t slots = 1; slots <= 9; slots++) {
        struct ring *r = ring(slots);
        for (int round = 0; round < 3; round++) {
            for (size_t i = 0; i < slots; i++) put(r, 10 * round + i);
            guarded(r);
            for (size_t i = 0; i < slots; i++) CHECK_EQ(take(r), 10 * round + i);
        }
    }
}
TEST(another_process_reads_what_this_one_wrote)
{
    struct ring *r = ring(2);
    put(r, 7);
    ended(other(r, -1));
    CHECK_EQ(told()->event, 7);
}
TEST(the_ring_may_lie_at_another_address_in_each_process)
{
    struct ring *r = ring(4);
    put(r, 1); put(r, 2);
    pid_t p = fork();
    if (!p) {
        struct ring *here = map();
        munmap(r, whole); /* only the new address is left */
        if (take(here) != 1 || take(here) != 2) _exit(1);
        put(here, 3);
        _exit(0);
    }
    ended(p);
    CHECK_EQ(take(r), 3);
}
TEST(a_third_event_waits_until_one_of_two_slots_is_free)
{
    struct ring *r = ring(2);
    put(r, 1); put(r, 2);
    pid_t p = other(r, 3);
    usleep(50000);
    CHECK(!is_done());
    CHECK_EQ(take(r), 1);
    ended(p);
    CHECK_EQ(told()->result, 0);
    CHECK_EQ(take(r), 2);
    CHECK_EQ(take(r), 3);
}
TEST(a_reader_waits_for_an_event)
{
    struct ring *r = ring(2);
    pid_t p = other(r, -1);
    usleep(50000);
    CHECK(!is_done());
    put(r, 42);
    ended(p);
    CHECK_EQ(told()->event, 42);
}
TEST(who_waits_does_not_keep_the_processor_busy)
{
    struct ring *r = ring(1);
    pid_t p = other(r, -1);
    usleep(200000);
    put(r, 1);
    ended(p);
    struct rusage used;
    getrusage(RUSAGE_CHILDREN, &used);
    double ms = (used.ru_utime.tv_sec + used.ru_stime.tv_sec) * 1e3 + (used.ru_utime.tv_usec + used.ru_stime.tv_usec) / 1e3;
    CHECK(ms < 80);
}
TEST(an_interrupted_writer_has_put_nothing)
{
    struct ring *r = ring(2);
    put(r, 1); put(r, 2);
    pid_t p = other(r, 3);
    while (!is_done()) { usleep(1000); kill(p, SIGUSR1); }
    ended(p);
    CHECK_EQ(told()->result, -1);
    CHECK_EQ(take(r), 1);
    put(r, 4);
    CHECK_EQ(take(r), 2);
    CHECK_EQ(take(r), 4);
}
TEST(an_interrupted_reader_has_taken_nothing)
{
    struct ring *r = ring(2);
    pid_t p = other(r, -1);
    while (!is_done()) { usleep(1000); kill(p, SIGUSR1); }
    ended(p);
    CHECK_EQ(told()->result, -1);
    put(r, 5); put(r, 6);
    CHECK_EQ(take(r), 5);
    CHECK_EQ(take(r), 6);
}
TEST(after_an_interruption_the_ring_still_has_all_its_slots_and_no_more)
{
    struct ring *r = ring(2);
    for (int i = 0; i < 3; i++) {
        pid_t p = other(r, -1); /* there is nothing to take */
        while (!is_done()) { usleep(1000); kill(p, SIGUSR1); }
        ended(p);
    }
    put(r, 1); put(r, 2);
    pid_t p = other(r, 3);
    usleep(50000);
    CHECK(!is_done()); /* two slots, however often somebody was interrupted */
    CHECK_EQ(take(r), 1);
    ended(p);
}
TEST(a_long_way_through_a_small_ring)
{
    enum { MANY = 5000 };
    struct ring *r = ring(5);
    pid_t p = fork();
    if (!p) {
        for (int i = 0; i < MANY; i++)
            if (ring_put(r, i) < 0) _exit(1);
        _exit(0);
    }
    for (int i = 0; i < MANY; i++) CHECK_EQ(take(r), i);
    ended(p);
    guarded(r);
}
