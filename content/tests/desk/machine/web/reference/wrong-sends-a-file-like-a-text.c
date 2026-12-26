/* A web server: ./web FOLDER PORT */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>

/* What a browser should do with a file, by the end of its name. */
static const char *kind_of(const char *path)
{
    static const char *kinds[][2] = {
        { ".html", "text/html; charset=utf-8" }, { ".css", "text/css" }, { ".js", "text/javascript" },
        { ".txt", "text/plain; charset=utf-8" }, { ".c", "text/plain; charset=utf-8" },
        { ".png", "image/png" }, { ".jpg", "image/jpeg" }, { ".svg", "image/svg+xml" },
    };
    const char *dot = strrchr(path, '.');
    for (size_t i = 0; dot != NULL && i < sizeof kinds / sizeof kinds[0]; i++)
        if (strcmp(dot, kinds[i][0]) == 0)
            return kinds[i][1];
    return "application/octet-stream";
}

/* Waits on this port, for visitors from this machine only. Returns the listening descriptor, or -1. */
static int open_port(int port)
{
    struct sockaddr_in here = { .sin_family = AF_INET, .sin_port = htons(port) };
    here.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    int on = 1, fd = socket(AF_INET, SOCK_STREAM, 0);
    if (fd < 0)
        return -1;
    setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &on, sizeof on);
    if (bind(fd, (struct sockaddr *)&here, sizeof here) < 0 || listen(fd, 64) < 0) {
        close(fd);
        return -1;
    }
    return fd;
}

/* Sends all of these bytes, in as many writes as it takes. 0, or -1 when the visitor has gone. */
static int send_all(int fd, const char *data, size_t size)
{
    while (size > 0) {
        ssize_t n = write(fd, data, size);
        if (n < 0 && errno == EINTR)
            continue;
        if (n < 0)
            return -1;
        data += n;
        size -= n;
    }
    return 0;
}

/* Sends the first lines of an answer, up to the empty one. */
static int send_head(int fd, const char *status, const char *kind, long long size)
{
    char head[400];
    int n = snprintf(head, sizeof head, "HTTP/1.0 %s\r\nContent-Type: %s\r\nContent-Length: %lld\r\nConnection: close\r\n\r\n",
                     status, kind, size);
    return send_all(fd, head, n);
}

static void refuse(int fd, const char *status)
{
    char text[100];
    int n = snprintf(text, sizeof text, "%s\n", status);
    if (send_head(fd, status, "text/plain", n) == 0)
        send_all(fd, text, n);
}

/* Reads up to the empty line that ends a question. 1 when it is there, 0 when the visitor sent something else, -1 when
   there was nothing at all. */
static int read_question(int fd, char *question, size_t room)
{
    size_t have = 0;
    question[0] = '\0';
    while (strstr(question, "\r\n\r\n") == NULL) {
        if (have == room - 1)
            return 0;
        ssize_t n = read(fd, question + have, room - 1 - have);
        if (n < 0 && errno == EINTR)
            continue;
        if (n <= 0)
            return have > 0 ? 0 : -1;
        have += n;
        question[have] = '\0';
    }
    return 1;
}

static void send_file(int visitor, const char *path)
{
    int file = open(path, O_RDONLY);
    struct stat about;
    if (file < 0 || fstat(file, &about) < 0 || !S_ISREG(about.st_mode)) {
        refuse(visitor, "404 Not Found");
    } else if (send_head(visitor, "200 OK", kind_of(path), about.st_size) == 0) {
        char part[65536];
        ssize_t n;
        while ((n = read(file, part, sizeof part)) > 0 && send_all(visitor, part, strnlen(part, n)) == 0)
            ;
    }
    if (file >= 0)
        close(file);
}

/* Reads what one visitor asks, and answers. */
static void serve(int visitor, const char *folder)
{
    char question[8192], method[16], target[4096], version[16], path[8192];
    int came = read_question(visitor, question, sizeof question);
    if (came < 0)
        return;
    if (!came || sscanf(question, "%15s %4095s %15s", method, target, version) != 3 || target[0] != '/'
        || strncmp(version, "HTTP/", 5) != 0) {
        refuse(visitor, "400 Bad Request");
        return;
    }
    if (strcmp(method, "GET") != 0) {
        refuse(visitor, "405 Method Not Allowed");
        return;
    }
    target[strcspn(target, "?")] = '\0';
    if (strstr(target, "..") != NULL) { /* it would lead out of the folder */
        refuse(visitor, "404 Not Found");
        return;
    }
    int whole = target[strlen(target) - 1] == '/';
    snprintf(path, sizeof path, "%s%s%s", folder, target, whole ? "index.html" : "");
    send_file(visitor, path);
}

int main(int argc, char **argv)
{
    const char *folder = argc > 1 ? argv[1] : ".";
    int port = argc > 2 ? atoi(argv[2]) : 8000;
    int listening = open_port(port);
    if (listening < 0) {
        perror("web");
        return 1;
    }
    printf("Open http://localhost:%d/ and end it with Ctrl+C.\n", port);
    fflush(stdout);
    signal(SIGCHLD, SIG_IGN); /* nobody asks how a child has ended, so the kernel need not remember it */
    for (;;) {
        int visitor = accept(listening, NULL, NULL);
        if (visitor < 0)
            continue;
        if (fork() == 0) {
            close(listening);
            serve(visitor, folder);
            exit(0);
        }
        close(visitor); /* the child has its own */
    }
}
