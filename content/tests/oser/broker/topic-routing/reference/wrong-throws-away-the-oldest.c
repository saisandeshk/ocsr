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
#include <sys/signalfd.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/un.h>
#include <unistd.h>

enum { LONGEST = 1024, LONGEST_TOPIC = 64, QUEUE = 64, CLIENTS = 1024, BUCKETS = 256 };

static int failed(const char *what)
{
    perror(what);
    return 1;
}

static void *need(void *p)
{
    if (!p) {
        perror("topic-routing");
        exit(1);
    }
    return p;
}

/* ---- The counters, in shared memory ---- */

struct counters {
    uint64_t published, delivered, dropped;
};
struct shared {
    pthread_mutex_t lock; /* held for a few instructions, never while something is printed or sent */
    struct counters counters;
};

static void lock(struct shared *s)
{
    /* A process that was killed while it held the lock must not stop all others. Its half update is one count. */
    if (pthread_mutex_lock(&s->lock) == EOWNERDEAD)
        pthread_mutex_consistent(&s->lock);
}

static void count(struct shared *s, uint64_t *counter)
{
    lock(s);
    ++*counter;
    pthread_mutex_unlock(&s->lock);
}

static struct shared *map_counters(int fd)
{
    struct shared *s = mmap(NULL, sizeof *s, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    return s == MAP_FAILED ? NULL : s;
}

static struct shared *create_counters(const char *name)
{
    /* O_TRUNC throws away what a broker that crashed has left. */
    int fd = shm_open(name, O_CREAT | O_TRUNC | O_RDWR, 0600);
    if (fd < 0)
        return NULL;
    struct shared *s = ftruncate(fd, sizeof *s) < 0 ? NULL : map_counters(fd);
    close(fd);
    if (!s)
        return NULL;
    pthread_mutexattr_t between_processes;
    pthread_mutexattr_init(&between_processes);
    pthread_mutexattr_setpshared(&between_processes, PTHREAD_PROCESS_SHARED);
    pthread_mutexattr_setrobust(&between_processes, PTHREAD_MUTEX_ROBUST);
    pthread_mutex_init(&s->lock, &between_processes);
    pthread_mutexattr_destroy(&between_processes);
    return s;
}

/* Prints the counters. Returns the exit status. */
static int status(const char *name)
{
    int fd = shm_open(name, O_RDWR, 0);
    if (fd < 0)
        return failed(name);
    struct stat st;
    struct shared *s = fstat(fd, &st) == 0 && st.st_size >= (off_t)sizeof *s ? map_counters(fd) : NULL;
    close(fd);
    if (!s) {
        fprintf(stderr, "%s: these are no counters of a broker\n", name);
        return 1;
    }
    lock(s);
    struct counters now = s->counters; /* all three of the same moment */
    pthread_mutex_unlock(&s->lock);
    printf("published %ju, delivered %ju, dropped %ju\n", (uintmax_t)now.published, (uintmax_t)now.delivered,
           (uintmax_t)now.dropped);
    return 0;
}

/* ---- Messages and clients ---- */

/* A message waits in many queues but exists once. The last queue that lets go of it frees it. */
struct message {
    size_t holders, size;
    char bytes[];
};

static struct message *message_new(const char *bytes, size_t size)
{
    struct message *m = need(malloc(sizeof *m + size));
    m->holders = 1;
    m->size = size;
    memcpy(m->bytes, bytes, size);
    return m;
}

static void let_go(struct message *m)
{
    if (--m->holders == 0)
        free(m);
}

struct client {
    int fd; /* -1 when this place is free */
    bool gone;
    size_t first, count;
    struct {
        struct message *message;
        bool counts; /* an answer to `subscribe` does not */
    } queue[QUEUE];
};

/* The clients who follow a topic, by their places. */
struct topic {
    struct topic *next;
    char name[LONGEST_TOPIC + 1];
    size_t count, room;
    int *members;
};

struct broker {
    struct shared *shared;
    int listener;
    int stop; /* can be read when SIGTERM came */
    struct client clients[CLIENTS];
    struct topic *topics[BUCKETS];
};

/* Sends what the socket takes, and leaves the rest for later. */
static void flush(struct broker *b, struct client *c)
{
    while (c->count > 0 && !c->gone) {
        struct message *m = c->queue[c->first].message;
        if (send(c->fd, m->bytes, m->size, MSG_DONTWAIT | MSG_NOSIGNAL) < 0) {
            if (errno == EINTR)
                continue;
            c->gone = errno != EAGAIN && errno != EWOULDBLOCK;
            return;
        }
        if (c->queue[c->first].counts)
            count(b->shared, &b->shared->counters.delivered);
        let_go(m);
        c->first = (c->first + 1) % QUEUE;
        c->count--;
    }
}

static void deliver(struct broker *b, struct client *c, struct message *m, bool counts)
{
    if (c->gone)
        return;
    if (c->count == QUEUE) {
        if (counts)
            count(b->shared, &b->shared->counters.dropped);
        let_go(c->queue[c->first].message);
        c->first = (c->first + 1) % QUEUE;
        c->count--;
    }
    size_t last = (c->first + c->count++) % QUEUE;
    c->queue[last].message = m;
    c->queue[last].counts = counts;
    m->holders++;
    flush(b, c);
}

/* ---- Topics ---- */

static struct topic **find_topic(struct broker *b, const char *name)
{
    size_t h = 14695981039346656037u;
    for (const char *p = name; *p; p++)
        h = (h ^ (unsigned char)*p) * 1099511628211u;
    struct topic **t = &b->topics[h % BUCKETS];
    while (*t && strcmp((*t)->name, name) != 0) /* the bucket alone does not say which topic it is */
        t = &(*t)->next;
    return t;
}

static void subscribe(struct broker *b, int place, const char *name)
{
    struct topic **found = find_topic(b, name), *t = *found;
    if (!t) {
        *found = t = need(calloc(1, sizeof *t));
        strcpy(t->name, name);
    }
    for (size_t i = 0; i < t->count; i++)
        if (t->members[i] == place)
            return;
    if (t->count == t->room) {
        t->room = t->room ? 2 * t->room : 4;
        t->members = need(realloc(t->members, t->room * sizeof *t->members));
    }
    t->members[t->count++] = place;
}

/* Takes a client out of all topics, and topics away that nobody follows any more. */
static void unsubscribe(struct broker *b, int place)
{
    for (size_t bucket = 0; bucket < BUCKETS; bucket++)
        for (struct topic **t = &b->topics[bucket]; *t;) {
            struct topic *this = *t;
            for (size_t i = 0; i < this->count; i++)
                if (this->members[i] == place)
                    this->members[i--] = this->members[--this->count];
            if (this->count > 0) {
                t = &this->next;
                continue;
            }
            *t = this->next;
            free(this->members);
            free(this);
        }
}

static void publish(struct broker *b, const char *topic, const char *bytes, size_t size)
{
    count(b->shared, &b->shared->counters.published);
    const struct topic *t = *find_topic(b, topic);
    if (!t)
        return;
    struct message *m = message_new(bytes, size);
    /* A client that turns out to be gone is only marked here, so the members stay as they are. */
    for (size_t i = 0; i < t->count; i++)
        deliver(b, &b->clients[t->members[i]], m, true);
    let_go(m);
}

/* ---- What clients say ---- */

static void answer(struct broker *b, int place, const char *topic)
{
    char text[LONGEST_TOPIC + 32];
    int size = snprintf(text, sizeof text, "subscribed %s", topic);
    struct message *m = message_new(text, size);
    deliver(b, &b->clients[place], m, false);
    let_go(m);
}

/* Follows one message of a client. `text` has a zero behind its `size` bytes. */
static void obey(struct broker *b, int place, char *text, size_t size)
{
    char topic[LONGEST_TOPIC + 1];
    char *rest = strchr(text, ' ');
    if (!rest)
        return;
    *rest++ = '\0';
    size_t length = strcspn(rest, " ");
    if (length == 0 || length > LONGEST_TOPIC)
        return;
    memcpy(topic, rest, length);
    topic[length] = '\0';

    if (strcmp(text, "subscribe") == 0 && rest[length] == '\0') {
        subscribe(b, place, topic);
        answer(b, place, topic);
    } else if (strcmp(text, "publish") == 0 && rest[length] == ' ') {
        publish(b, topic, rest, size - (rest - text));
    }
}

static void receive(struct broker *b, int place)
{
    struct client *c = &b->clients[place];
    char text[LONGEST + 1];
    struct iovec part = { text, LONGEST };
    struct msghdr header = { .msg_iov = &part, .msg_iovlen = 1 };
    ssize_t size = recvmsg(c->fd, &header, MSG_DONTWAIT);
    if (size < 0 && (errno == EAGAIN || errno == EINTR))
        return;
    if (size <= 0) {
        c->gone = true;
        return;
    }
    if (header.msg_flags & MSG_TRUNC)
        return;
    text[size] = '\0';
    obey(b, place, text, size);
}

static void remove_client(struct broker *b, int place)
{
    struct client *c = &b->clients[place];
    unsubscribe(b, place);
    for (; c->count > 0; c->count--, c->first = (c->first + 1) % QUEUE)
        let_go(c->queue[c->first].message);
    close(c->fd);
    *c = (struct client){ .fd = -1 };
}

static void accept_client(struct broker *b)
{
    int fd = accept(b->listener, NULL, NULL);
    if (fd < 0)
        return;
    for (int i = 0; i < CLIENTS; i++)
        if (b->clients[i].fd < 0) {
            b->clients[i] = (struct client){ .fd = fd };
            return;
        }
    close(fd); /* there are too many already */
}

/* ---- The loop ---- */

/* Routes messages until SIGTERM. */
static void run(struct broker *b)
{
    enum { STOP, NEW, FIRST }; /* from the third place on come the clients */
    static struct pollfd fds[FIRST + CLIENTS];
    static int places[FIRST + CLIENTS];
    fds[STOP] = (struct pollfd){ .fd = b->stop, .events = POLLIN };
    fds[NEW] = (struct pollfd){ .fd = b->listener, .events = POLLIN };
    for (;;) {
        nfds_t count = FIRST;
        for (int i = 0; i < CLIENTS; i++) {
            struct client *c = &b->clients[i];
            if (c->fd < 0)
                continue;
            places[count] = i;
            /* A socket can nearly always be written to. That is only of interest while something waits. */
            fds[count++] = (struct pollfd){ .fd = c->fd, .events = POLLIN | (c->count ? POLLOUT : 0) };
        }
        if (poll(fds, count, -1) < 0) {
            if (errno == EINTR)
                continue;
            perror("poll");
            return;
        }
        if (fds[STOP].revents)
            return;
        for (nfds_t i = FIRST; i < count; i++) {
            struct client *c = &b->clients[places[i]];
            if (fds[i].revents & POLLOUT)
                flush(b, c);
            if (fds[i].revents & ~POLLOUT && !c->gone)
                receive(b, places[i]);
        }
        /* Only now nobody holds a place any more that could be given away again. */
        for (nfds_t i = FIRST; i < count; i++)
            if (b->clients[places[i]].gone)
                remove_client(b, places[i]);
        if (fds[NEW].revents)
            accept_client(b);
    }
}

/* Sets everything up, routes messages, and cleans up. Returns the exit status. */
static int serve(const char *path, const char *name)
{
    struct sockaddr_un address = { .sun_family = AF_UNIX };
    if (strlen(path) >= sizeof address.sun_path) {
        fprintf(stderr, "%s: this path is too long for a socket\n", path);
        return 1;
    }
    strcpy(address.sun_path, path);

    struct broker *b = need(calloc(1, sizeof *b));
    for (int i = 0; i < CLIENTS; i++)
        b->clients[i].fd = -1;

    /* SIGTERM becomes something to read. So it is noticed also when there is always a message. */
    sigset_t blocked;
    sigemptyset(&blocked);
    sigaddset(&blocked, SIGTERM);
    sigprocmask(SIG_BLOCK, &blocked, NULL);
    b->stop = signalfd(-1, &blocked, 0);
    if (b->stop < 0) {
        free(b);
        return failed("signalfd");
    }

    /* The path comes first: who gets it owns the counters too. */
    b->listener = socket(AF_UNIX, SOCK_SEQPACKET, 0);
    if (b->listener < 0 || bind(b->listener, (struct sockaddr *)&address, sizeof address) < 0) {
        free(b);
        return failed(path);
    }
    int result = 0;
    b->shared = create_counters(name);
    if (!b->shared)
        result = failed(name);
    else if (listen(b->listener, SOMAXCONN) < 0)
        result = failed(path);
    else
        run(b);

    unlink(path);
    if (b->shared)
        shm_unlink(name);
    for (int i = 0; i < CLIENTS; i++)
        if (b->clients[i].fd >= 0)
            remove_client(b, i);
    close(b->listener);
    close(b->stop);
    free(b);
    return result;
}

int main(int argc, char **argv)
{
    if (argc == 4 && strcmp(argv[1], "serve") == 0)
        return serve(argv[2], argv[3]);
    if (argc == 3 && strcmp(argv[1], "status") == 0)
        return status(argv[2]);
    fprintf(stderr, "usage: topic-routing serve path counters | topic-routing status counters\n");
    return 2;
}
