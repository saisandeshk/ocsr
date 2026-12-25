#define _GNU_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/eventfd.h>
#include <sys/file.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/time.h>
#include <sys/timerfd.h>
#include <sys/uio.h>
#include <sys/un.h>
#include <time.h>
#include <unistd.h>

/* As many kinds of calls as fit into one small program. */
static void hear(int s) { (void)s; }

int main(void) {
  char b[300];
  int f = open("a \"b\", c.txt", O_RDWR | O_CREAT | O_TRUNC, 0644);
  write(f, "tab\there, quote\" and \\ and \001\303\251\n", 32);
  lseek(f, 0, SEEK_SET);
  read(f, b, 10);
  pread(f, b, 5, 4);
  pwrite(f, "X", 1, 0);
  struct iovec v[2] = {{"one ", 4}, {"two\n", 4}};
  writev(f, v, 2);
  fsync(f);
  ftruncate(f, 20);
  struct stat s;
  fstat(f, &s);
  stat("nothing", &s);
  fchmod(f, 0600);
  flock(f, LOCK_EX);
  int g = dup(f);
  fcntl(g, F_SETFD, FD_CLOEXEC);
  fcntl(g, F_GETFL);
  close(g);
  close(77);
  mkdir("d", 0755);
  rename("a \"b\", c.txt", "d/new");
  symlink("d/new", "link");
  readlink("link", b, sizeof b);
  link("d/new", "d/other");
  unlink("d/other");
  DIR *d = opendir("d");
  while (readdir(d)) {
  }
  closedir(d);
  access("d/new", R_OK);
  chdir("d");
  getcwd(b, sizeof b);
  chdir("..");
  open("/etc/shadow", O_RDONLY);
  open("d", O_WRONLY);

  char *m = mmap(0, 8192, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
  char *n = mmap(0, 20, PROT_READ, MAP_SHARED, f, 0);
  mprotect(m, 4096, PROT_READ);
  munmap(m, 8192);
  munmap(n, 20);
  free(malloc(1 << 20));

  int p[2];
  pipe(p);
  struct pollfd w = {p[0], POLLIN, 0};
  poll(&w, 1, 5);
  fcntl(p[0], F_SETFL, O_NONBLOCK);
  read(p[0], b, 1);
  write(p[1], "12345", 5);
  poll(&w, 1, -1);
  read(p[0], b, 300);
  close(p[0]);
  signal(SIGPIPE, SIG_IGN);
  write(p[1], "x", 1);
  close(p[1]);

  struct sigaction a = {.sa_handler = hear};
  sigaction(SIGUSR1, &a, 0);
  kill(getpid(), SIGUSR1);
  struct itimerval t = {{0, 0}, {0, 3000}};
  signal(SIGALRM, hear);
  setitimer(ITIMER_REAL, &t, 0);
  pause();
  nanosleep(&(struct timespec){0, 2000000}, 0);

  int u[2];
  socketpair(AF_UNIX, SOCK_STREAM, 0, u);
  send(u[0], "hi", 2, 0);
  recv(u[1], b, 300, 0);
  shutdown(u[0], SHUT_WR);
  recv(u[1], b, 300, 0);
  close(u[0]);
  close(u[1]);
  int e = eventfd(0, 0);
  write(e, &(long){3}, 8);
  read(e, b, 8);
  int c = timerfd_create(CLOCK_MONOTONIC, 0);
  timerfd_settime(c, 0, &(struct itimerspec){{0, 0}, {0, 1000000}}, 0);
  read(c, b, 8);
  int x = socket(AF_UNIX, SOCK_STREAM, 0);
  struct sockaddr_un un = {AF_UNIX, "nobody.sock"};
  connect(x, (void *)&un, sizeof un);
  getppid();
  umask(022);
  struct winsize z;
  ioctl(1, TIOCGWINSZ, &z);
  unlink("link");
  rmdir("d");
  puts("done");
  exit(3);
}
