#define _GNU_SOURCE /* ppoll */
#include <errno.h>
#include <poll.h>
#include <signal.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>

enum {
    MOST = 1000, /* bytes in a message */
    ROOM = 256   /* connections at a time */
};

static int failed(const char *what)
{
    fprintf(stderr, "talk: ");
    perror(what);
    return 1;
}

/* A path that does not fit is an error. Its beginning would be the name of something else. */
static bool address_of(const char *path, struct sockaddr_un *address)
{
    *address = (struct sockaddr_un){ .sun_family = AF_UNIX };
    if (strlen(path) >= sizeof address->sun_path) {
        errno = ENAMETOOLONG;
        return false;
    }
    strcpy(address->sun_path, path);
    return true;
}

static int send_all(const char *path, char **words)
{
    for (char **word = words; *word; word++)
        if (!**word || strlen(*word) > MOST) {
            fprintf(stderr, "talk: a message has 1 to %d bytes\n", MOST);
            return 1;
        }
    struct sockaddr_un address;
    const int fd = socket(AF_UNIX, SOCK_SEQPACKET, 0);
    if (fd < 0 || !address_of(path, &address) || connect(fd, (struct sockaddr *)&address, sizeof address) < 0)
        return failed(path);
    for (char **word = words; *word; word++)
        if (send(fd, *word, strlen(*word), 0) < 0)
            return failed(path);
    return 0;
}

static volatile sig_atomic_t stop;

static void note(int signal)
{
    (void)signal;
    stop = 1;
}

/* Reads one message, and says whether the connection is still open. */
static bool hear(int fd, unsigned long number)
{
    char message[MOST + 1]; /* one more, to see that a message is too long */
    const ssize_t n = recv(fd, message, sizeof message, 0);
    if (n <= 0)
        printf("%lu closed\n", number);
    else if (n > MOST)
        printf("%lu too long\n", number);
    else
        printf("%lu %.*s\n", number, (int)n, message);
    return n > 0;
}

static int serve(int listener, const sigset_t *open_to_signals)
{
    struct pollfd polls[1 + ROOM] = { { .events = POLLIN } }; /* the listener comes first */
    unsigned long numbers[1 + ROOM], last = 0;
    size_t count = 0;
    for (;;) {
        polls[0].fd = count < ROOM ? listener : -1; /* without room, new ones wait in the queue of the kernel */
        const int ready = ppoll(polls, 1 + count, NULL, open_to_signals);
        if (stop)
            return 0;
        if (ready < 0) {
            if (errno == EINTR)
                continue;
            return failed("poll");
        }
        /* From the last to the first: the last one takes the place of one that is closed, and has had its turn. */
        for (size_t i = count; i > 0; i--)
            if (polls[i].revents & POLLHUP || (polls[i].revents && !hear(polls[i].fd, numbers[i]))) {
                if (polls[i].revents & POLLHUP)
                    printf("%lu closed\n", numbers[i]);
                close(polls[i].fd);
                polls[i] = polls[count];
                numbers[i] = numbers[count--];
            }
        if (polls[0].revents) {
            const int fd = accept(listener, NULL, NULL);
            if (fd < 0) {
                failed("accept");
                continue;
            }
            polls[++count] = (struct pollfd){ .fd = fd, .events = POLLIN };
            numbers[count] = ++last;
            printf("%lu opened\n", last);
        }
    }
}

static int listen_at(const char *path)
{
    /* The signal is let in only while ppoll waits. So it cannot come between the look at `stop` and the wait. */
    sigset_t term, before;
    sigemptyset(&term);
    sigaddset(&term, SIGTERM);
    const struct sigaction action = { .sa_handler = note };
    if (sigprocmask(SIG_BLOCK, &term, &before) < 0 || sigaction(SIGTERM, &action, NULL) < 0)
        return failed("signals");

    struct sockaddr_un address;
    const int fd = socket(AF_UNIX, SOCK_SEQPACKET, 0);
    if (fd < 0 || !address_of(path, &address) || bind(fd, (struct sockaddr *)&address, sizeof address) < 0)
        return failed(path);
    int status;
    if (listen(fd, SOMAXCONN) < 0) {
        status = failed(path);
    } else {
        printf("listening\n");
        status = serve(fd, &before);
    }
    unlink(path); /* only now: before bind it was not ours */
    return status;
}

int main(int argc, char **argv)
{
    setvbuf(stdout, NULL, _IOLBF, 0);
    if (argc == 3 && strcmp(argv[1], "listen") == 0)
        return listen_at(argv[2]);
    if (argc > 3 && strcmp(argv[1], "send") == 0)
        return send_all(argv[2], argv + 3);
    fprintf(stderr, "usage: talk listen PATH | talk send PATH MESSAGE...\n");
    return 1;
}
