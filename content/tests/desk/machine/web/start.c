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

/* Reads what one visitor asks, and answers. */
static void serve(int visitor, const char *folder)
{
    char question[8192];
    ssize_t n = read(visitor, question, sizeof question);
    if (n <= 0)
        return;
    printf("Somebody asks:\n%.*s", (int)n, question);
    fflush(stdout);

    /* Until your server knows the files in its folder, everybody gets the same page. */
    (void)folder, (void)kind_of;
    static const char page[] = "<h1>It answers.</h1><p>But it does not listen yet to what you ask.</p>";
    char head[200];
    int size = snprintf(head, sizeof head,
                        "HTTP/1.0 200 OK\r\nContent-Type: text/html\r\nContent-Length: %zu\r\n\r\n",
                        strlen(page));
    if (write(visitor, head, size) < 0 || write(visitor, page, strlen(page)) < 0)
        perror("write");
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
    for (;;) {
        int visitor = accept(listening, NULL, NULL);
        if (visitor < 0)
            continue;
        serve(visitor, folder);
        close(visitor);
    }
}
