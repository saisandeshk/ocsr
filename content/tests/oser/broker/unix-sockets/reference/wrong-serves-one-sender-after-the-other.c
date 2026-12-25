#include <errno.h>
#include <poll.h>
#include <signal.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/signalfd.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>

enum { LONGEST = 1024 };

static int failed(const char *what)
{
    perror(what);
    return 1;
}

/* The address for a path. False when it is too long for one: a part of it would be another path. */
static bool address_of(const char *path, struct sockaddr_un *address)
{
    *address = (struct sockaddr_un){ .sun_family = AF_UNIX };
    if (strlen(path) >= sizeof address->sun_path) {
        fprintf(stderr, "%s: this path is too long for a socket\n", path);
        return false;
    }
    strcpy(address->sun_path, path);
    return true;
}

/* What the listener waits for: SIGTERM, new senders, and from the third place on what the connected ones say. */
enum { STOP, NEW, FIRST };
struct senders {
    struct pollfd *fds;
    int *numbers;
    size_t count, room;
};

static bool add(struct senders *s, int fd, int number)
{
    if (s->count == s->room) {
        size_t room = s->room ? 2 * s->room : 8;
        struct pollfd *fds = realloc(s->fds, room * sizeof *fds);
        if (!fds)
            return false;
        s->fds = fds;
        int *numbers = realloc(s->numbers, room * sizeof *numbers);
        if (!numbers)
            return false;
        s->numbers = numbers;
        s->room = room;
    }
    s->fds[s->count] = (struct pollfd){ .fd = fd, .events = POLLIN };
    s->numbers[s->count++] = number;
    return true;
}

/* Reads one message and prints it. False when the sender is gone. */
static bool receive(int fd, int number)
{
    char message[LONGEST];
    struct iovec part = { message, sizeof message };
    struct msghdr header = { .msg_iov = &part, .msg_iovlen = 1 };
    ssize_t size = recvmsg(fd, &header, MSG_DONTWAIT);
    if (size < 0 && (errno == EAGAIN || errno == EINTR))
        return true;
    if (size <= 0) {
        printf("%d closed\n", number);
        return false;
    }
    if (header.msg_flags & MSG_TRUNC) /* the rest of it is lost, so the beginning is worth nothing */
        printf("%d: too long\n", number);
    else
        printf("%d: %.*s\n", number, (int)size, message);
    return true;
}

/* Prints what the senders say, until SIGTERM. Returns the exit status. */
static int listen_at(const char *path)
{
    struct sockaddr_un address;
    if (!address_of(path, &address))
        return 1;
    setvbuf(stdout, NULL, _IOLBF, 0);

    /* SIGTERM becomes something to read. So it is noticed like a message, and also when there is always a message. */
    sigset_t blocked;
    sigemptyset(&blocked);
    sigaddset(&blocked, SIGTERM);
    sigprocmask(SIG_BLOCK, &blocked, NULL);
    int stop = signalfd(-1, &blocked, 0);
    if (stop < 0)
        return failed("signalfd");

    int listener = socket(AF_UNIX, SOCK_SEQPACKET, 0);
    if (listener < 0)
        return failed("socket");
    if (bind(listener, (struct sockaddr *)&address, sizeof address) < 0) {
        int status = failed(path); /* what is there belongs to somebody else */
        close(listener);
        close(stop);
        return status;
    }
    struct senders senders = { 0 };
    int last = 0, status = 0;
    if (listen(listener, SOMAXCONN) < 0 || !add(&senders, stop, 0) || !add(&senders, listener, 0))
        status = failed(path);

    while (status == 0) {
        if (poll(senders.fds, senders.count, -1) < 0) {
            if (errno != EINTR)
                status = failed("poll");
            continue;
        }
        if (senders.fds[STOP].revents)
            break;
        /* From the back, so that the last one can take the place of one that is gone. */
        for (size_t i = senders.count; i-- > FIRST;) {
            if (!senders.fds[i].revents || receive(senders.fds[i].fd, senders.numbers[i]))
                continue;
            close(senders.fds[i].fd);
            senders.count--;
            senders.fds[i] = senders.fds[senders.count];
            senders.numbers[i] = senders.numbers[senders.count];
        }
        if (senders.fds[NEW].revents) {
            int fd = accept(listener, NULL, NULL);
            if (fd < 0)
                continue;
            struct pollfd two[] = { senders.fds[STOP], { .fd = fd, .events = POLLIN } };
            last++;
            while (poll(two, 2, -1) < 0 || (!two[0].revents && receive(fd, last)))
                ;
            close(fd);
        }
    }

    for (size_t i = 0; i < senders.count; i++)
        close(senders.fds[i].fd);
    free(senders.fds);
    free(senders.numbers);
    unlink(path);
    return status;
}

/* Sends each of these messages by itself. Returns the exit status. */
static int send_to(const char *path, char **messages, int count)
{
    struct sockaddr_un address;
    if (!address_of(path, &address))
        return 1;
    for (int i = 0; i < count; i++)
        if (strlen(messages[i]) > LONGEST) {
            fprintf(stderr, "a message has at most %d bytes\n", LONGEST);
            return 1;
        }
    int fd = socket(AF_UNIX, SOCK_SEQPACKET, 0);
    if (fd < 0)
        return failed("socket");
    int status = 0;
    if (connect(fd, (struct sockaddr *)&address, sizeof address) < 0)
        status = failed(path);
    for (int i = 0; i < count && status == 0; i++)
        if (send(fd, messages[i], strlen(messages[i]), MSG_NOSIGNAL) < 0)
            status = failed("send");
    close(fd);
    return status;
}

int main(int argc, char **argv)
{
    if (argc == 3 && strcmp(argv[1], "listen") == 0)
        return listen_at(argv[2]);
    if (argc >= 3 && strcmp(argv[1], "send") == 0)
        return send_to(argv[2], argv + 3, argc - 3);
    fprintf(stderr, "usage: unix-sockets listen path | unix-sockets send path message...\n");
    return 2;
}
