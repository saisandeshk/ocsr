#define _GNU_SOURCE /* ppoll */
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <pthread.h>
#include <signal.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/un.h>
#include <unistd.h>

enum {
    MOST_TOPIC = 31,
    MOST_TEXT = 1000,
    MOST_REQUEST = sizeof "publish  " - 1 + MOST_TOPIC + MOST_TEXT,
    WAITING = 16, /* messages for one client */
    CLIENTS = 256,
    BUCKETS = 1024
};

static int failed(const char *what)
{
    fprintf(stderr, "broker: ");
    perror(what);
    return 1;
}

static void *allocate(size_t size)
{
    void *memory = calloc(1, size);
    if (!memory)
        exit(failed("memory"));
    return memory;
}

/* ---- The totals. The broker counts in `now`, and shows a copy when the numbers fit together. ---- */

struct totals {
    uint64_t published, delivered, pending, dropped;
};

struct shared {
    pthread_mutex_t lock;
    struct totals totals;
};

static struct totals now;
static struct shared *shown;

static void lock(struct shared *shared)
{
    /* A status program may have been killed with the lock. It only reads, so the totals are good. */
    if (pthread_mutex_lock(&shared->lock) == EOWNERDEAD)
        pthread_mutex_consistent(&shared->lock);
}

static void show(void)
{
    lock(shown);
    shown->totals = now;
    pthread_mutex_unlock(&shown->lock);
}

static struct shared *map_shared(int fd)
{
    void *shared = mmap(NULL, sizeof(struct shared), PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    close(fd);
    return shared == MAP_FAILED ? NULL : shared;
}

static struct shared *make_shared(const char *name)
{
    const int fd = shm_open(name, O_RDWR | O_CREAT | O_EXCL, 0600);
    if (fd < 0)
        return NULL;
    struct shared *shared = ftruncate(fd, sizeof *shared) < 0 ? NULL : map_shared(fd);
    if (!shared) {
        shm_unlink(name);
        return NULL;
    }
    pthread_mutexattr_t across;
    pthread_mutexattr_init(&across);
    pthread_mutexattr_setpshared(&across, PTHREAD_PROCESS_SHARED);
    pthread_mutexattr_setrobust(&across, PTHREAD_MUTEX_ROBUST);
    pthread_mutex_init(&shared->lock, &across);
    pthread_mutexattr_destroy(&across);
    return shared;
}

static int status(const char *name)
{
    const int fd = shm_open(name, O_RDWR, 0); /* a lock is written to, also by one who only reads the totals */
    struct stat about;
    if (fd < 0 || fstat(fd, &about) < 0)
        return failed(name);
    struct shared *shared = about.st_size < (off_t)sizeof *shared ? NULL : map_shared(fd);
    if (!shared) {
        fprintf(stderr, "broker: %s: no totals in it\n", name);
        return 1;
    }
    lock(shared);
    const struct totals t = shared->totals;
    pthread_mutex_unlock(&shared->lock); /* before the slow part */
    printf("published %ju\ndelivered %ju\npending %ju\ndropped %ju\n", (uintmax_t)t.published, (uintmax_t)t.delivered,
           (uintmax_t)t.pending, (uintmax_t)t.dropped);
    return 0;
}

/* ---- Clients and what waits for them ---- */

/* One message lies in the queues of all its clients. The last one to let it go frees it. */
struct message {
    unsigned uses;
    bool published; /* and not an answer, which no total counts */
    size_t length;
    char text[];
};

struct client {
    struct message *queue[WAITING + 1]; /* a ring. An answer has room beside the 16 messages */
    unsigned first, count;
    unsigned answers; /* in the queue. While there is one, no more requests are read */
    bool gone;        /* closed at the end of the round, when nobody walks over the clients of a topic */
    struct subscription *subscriptions;
};

static struct client clients[CLIENTS];
static struct pollfd polls[CLIENTS + 1]; /* of the clients, and then of the listener. Free places have the descriptor -1 */

static struct message *message(bool published, const char *a, size_t a_length, const char *b, size_t b_length)
{
    struct message *m = allocate(sizeof *m + a_length + b_length);
    m->uses = 1;
    m->published = published;
    m->length = a_length + b_length;
    memcpy(m->text, a, a_length);
    memcpy(m->text + a_length, b, b_length);
    return m;
}

static void let_go(struct message *m)
{
    if (--m->uses == 0)
        free(m);
}

static struct message *take_first(struct client *c)
{
    struct message *m = c->queue[c->first];
    c->first = (c->first + 1) % (WAITING + 1);
    c->count--;
    if (m->published)
        now.pending--;
    else
        c->answers--;
    return m;
}

/* Sends what the socket takes now. */
static void flush(struct client *c)
{
    while (c->count > 0) {
        const struct message *next = c->queue[c->first];
        if (send(polls[c - clients].fd, next->text, next->length, MSG_DONTWAIT) < 0) {
            if (errno != EAGAIN && errno != EWOULDBLOCK)
                c->gone = true;
            return;
        }
        now.delivered += next->published;
        let_go(take_first(c));
        show();
    }
}

static void give(struct client *c, struct message *m)
{
    if (m->published && c->count - c->answers == WAITING) {
        now.dropped++;
        return;
    }
    if (m->published)
        now.pending++;
    else
        c->answers++;
    m->uses++;
    c->queue[(c->first + c->count++) % (WAITING + 1)] = m;
    flush(c);
}

static void answer(struct client *c, const char *text, const char *topic, size_t length)
{
    struct message *m = message(false, text, strlen(text), topic, length);
    give(c, m);
    let_go(m);
}

/* ---- Topics: a hash table of those that somebody follows ---- */

struct subscription {
    struct client *client;
    struct topic *topic;
    struct subscription *next_client; /* of the same topic */
    struct subscription *next_topic;  /* of the same client */
};

struct topic {
    struct topic *next; /* in the same bucket */
    struct subscription *subscriptions;
    size_t length;
    char name[MOST_TOPIC];
};

static struct topic *buckets[BUCKETS];

/* The link that points to this topic, or the one at the end of its bucket. */
static struct topic **find(const char *name, size_t length)
{
    uint32_t hash = 2166136261;
    for (size_t i = 0; i < length; i++)
        hash = (hash ^ (unsigned char)name[i]) * 16777619;
    struct topic **at = &buckets[hash % BUCKETS];
    while (*at && !((*at)->length == length && memcmp((*at)->name, name, length) == 0))
        at = &(*at)->next;
    return at;
}

static void subscribe(struct client *c, const char *name, size_t length)
{
    struct topic **at = find(name, length);
    if (!*at) {
        *at = allocate(sizeof **at);
        (*at)->length = length;
        memcpy((*at)->name, name, length);
    }
    struct topic *t = *at;
    for (const struct subscription *s = c->subscriptions; s; s = s->next_topic)
        if (s->topic == t)
            return;
    struct subscription *s = allocate(sizeof *s);
    *s = (struct subscription){ .client = c, .topic = t, .next_client = t->subscriptions, .next_topic = c->subscriptions };
    t->subscriptions = s;
    c->subscriptions = s;
}

static void unsubscribe_all(struct client *c)
{
    while (c->subscriptions) {
        struct subscription *s = c->subscriptions;
        struct topic *t = s->topic;
        c->subscriptions = s->next_topic;
        struct subscription **at = &t->subscriptions;
        while (*at != s)
            at = &(*at)->next_client;
        *at = s->next_client;
        free(s);
        if (!t->subscriptions) {
            *find(t->name, t->length) = t->next;
            free(t);
        }
    }
}

/* ---- Requests ---- */

static bool good_topic(const char *name, size_t length)
{
    return length >= 1 && length <= MOST_TOPIC && !memchr(name, ' ', length);
}

/* Returns the length of what comes behind the word, or 0 when the request does not begin with it. */
static size_t after(const char *word, const char *request, size_t length)
{
    const size_t n = strlen(word);
    return length > n && memcmp(request, word, n) == 0 ? length - n : 0;
}

/* Does what the request says. False when it says nothing that the broker knows. */
static bool obey(struct client *c, const char *request, size_t length)
{
    size_t rest = after("subscribe ", request, length);
    if (rest) {
        const char *topic = request + length - rest;
        if (!good_topic(topic, rest))
            return false;
        subscribe(c, topic, rest);
        answer(c, "subscribed ", topic, rest);
        return true;
    }
    rest = after("publish ", request, length);
    const char *topic = request + length - rest;
    const char *space = memchr(topic, ' ', rest);
    if (!space || !good_topic(topic, (size_t)(space - topic)))
        return false;
    const size_t text = rest - (size_t)(space - topic) - 1;
    if (text < 1 || text > MOST_TEXT)
        return false;
    now.published++;
    show();
    struct message *m = message(true, topic, rest, "", 0); /* the subscribers get the same words */
    const struct topic *t = *find(topic, (size_t)(space - topic));
    for (const struct subscription *s = t ? t->subscriptions : NULL; s; s = s->next_client)
        give(s->client, m);
    let_go(m);
    return true;
}

static void hear(struct client *c)
{
    char request[MOST_REQUEST + 1]; /* one more, to see that a request is too long */
    const ssize_t n = recv(polls[c - clients].fd, request, sizeof request, MSG_DONTWAIT);
    if (n == 0 || (n < 0 && errno != EAGAIN && errno != EWOULDBLOCK))
        c->gone = true;
    else if (n > 0 && (n > MOST_REQUEST || !obey(c, request, (size_t)n)))
        answer(c, "error", "", 0);
}

static void forget(struct client *c)
{
    unsubscribe_all(c);
    while (c->count > 0) {
        struct message *m = take_first(c);
        now.dropped += m->published;
        let_go(m);
    }
    close(polls[c - clients].fd);
    polls[c - clients].fd = -1;
    *c = (struct client){ 0 }; /* the place and the descriptor will belong to another client */
}

/* ---- The loop ---- */

static volatile sig_atomic_t stop;

static void note(int signal)
{
    (void)signal;
    stop = 1;
}

static int serve(int listener, const sigset_t *open_to_signals)
{
    for (int i = 0; i < CLIENTS; i++)
        polls[i].fd = -1;
    for (;;) {
        int place = -1;
        for (int i = 0; i < CLIENTS; i++) {
            if (polls[i].fd < 0)
                place = i;
            /* A socket nearly always has room. So the question is asked only when something waits. */
            polls[i].events = (short)((clients[i].answers ? 0 : POLLIN) | (clients[i].count ? POLLOUT : 0));
        }
        polls[CLIENTS] = (struct pollfd){ .fd = place < 0 ? -1 : listener, .events = POLLIN };

        const int ready = ppoll(polls, CLIENTS + 1, NULL, open_to_signals);
        if (stop)
            return 0;
        if (ready < 0) {
            if (errno == EINTR)
                continue;
            return failed("poll");
        }
        for (int i = 0; i < CLIENTS; i++) {
            struct client *c = &clients[i];
            if (polls[i].fd < 0 || !polls[i].revents)
                continue;
            flush(c);
            if (!c->gone && !c->answers)
                hear(c);
        }
        for (int i = 0; i < CLIENTS; i++)
            if (clients[i].gone)
                forget(&clients[i]);
        if (polls[CLIENTS].revents) {
            polls[place].fd = accept(listener, NULL, NULL);
            if (polls[place].fd < 0)
                failed("accept");
        }
        show();
    }
}

static int listen_at(const char *path)
{
    struct sockaddr_un address = { .sun_family = AF_UNIX };
    if (strlen(path) >= sizeof address.sun_path) {
        errno = ENAMETOOLONG;
        return -1;
    }
    strcpy(address.sun_path, path);
    const int fd = socket(AF_UNIX, SOCK_SEQPACKET, 0);
    if (fd < 0 || bind(fd, (struct sockaddr *)&address, sizeof address) < 0)
        return -1;
    if (listen(fd, SOMAXCONN) < 0) {
        unlink(path);
        return -1;
    }
    return fd;
}

static int run(const char *path, const char *name)
{
    /* The signal is let in only while ppoll waits. So it cannot come between the look at `stop` and the wait. */
    sigset_t term, before;
    sigemptyset(&term);
    sigaddset(&term, SIGTERM);
    const struct sigaction action = { .sa_handler = note };
    if (sigprocmask(SIG_BLOCK, &term, &before) < 0 || sigaction(SIGTERM, &action, NULL) < 0)
        return failed("signals");

    shown = make_shared(name);
    if (!shown)
        return failed(name);
    int result;
    const int listener = listen_at(path);
    if (listener < 0) {
        result = failed(path);
    } else {
        printf("serving\n");
        fflush(stdout);
        result = serve(listener, &before); /* waiting messages are lost: the clients may never read them */
        unlink(path);
    }
    shm_unlink(name);
    return result;
}

int main(int argc, char **argv)
{
    if (argc == 4 && strcmp(argv[1], "serve") == 0)
        return run(argv[2], argv[3]);
    if (argc == 3 && strcmp(argv[1], "status") == 0)
        return status(argv[2]);
    fprintf(stderr, "usage: broker serve PATH NAME | broker status NAME\n");
    return 1;
}
