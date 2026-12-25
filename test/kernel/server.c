#include <arpa/inet.h>
#include <netinet/in.h>
#include <stdio.h>
#include <string.h>
#include <sys/epoll.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <unistd.h>

/* A server that answers whoever has something to say, and two clients of its own. */
static void client(int port, const char *says, int after) {
  usleep(after * 1000);
  int s = socket(AF_INET, SOCK_STREAM, 0);
  struct sockaddr_in to = {.sin_family = AF_INET, .sin_port = port, .sin_addr.s_addr = htonl(INADDR_LOOPBACK)};
  connect(s, (void *)&to, sizeof to);
  usleep(20000);
  write(s, says, strlen(says));
  char b[100];
  read(s, b, sizeof b);
  close(s);
  _exit(0);
}

int main(void) {
  int l = socket(AF_INET, SOCK_STREAM, 0);
  struct sockaddr_in at = {.sin_family = AF_INET, .sin_addr.s_addr = htonl(INADDR_LOOPBACK)};
  socklen_t n = sizeof at;
  bind(l, (void *)&at, n);
  listen(l, 16);
  getsockname(l, (void *)&at, &n);
  if (!fork()) client(at.sin_port, "GET /one", 5);
  if (!fork()) client(at.sin_port, "GET /two", 10);
  int e = epoll_create1(0);
  struct epoll_event ev = {EPOLLIN, {.fd = l}}, got[8];
  epoll_ctl(e, EPOLL_CTL_ADD, l, &ev);
  for (int left = 2; left > 0;) {
    int k = epoll_wait(e, got, 8, -1);
    for (int i = 0; i < k; i++) {
      int f = got[i].data.fd;
      if (f == l) {
        ev.data.fd = accept(l, 0, 0);
        epoll_ctl(e, EPOLL_CTL_ADD, ev.data.fd, &ev);
        continue;
      }
      char b[100];
      ssize_t r = read(f, b, sizeof b);
      if (r > 0) write(f, "200 OK\n", 7);
      else {
        close(f);
        left--;
      }
    }
  }
  while (wait(0) > 0) {
  }
  return 0;
}
