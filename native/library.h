// Part of shim.c: library functions that store something for the program. Each calls the library's own and then says
// what that has written, because a zero over a zero cannot be seen from outside and would be shown as never written.
#include <arpa/inet.h>
#include <inttypes.h>
#include <math.h>
#include <netdb.h>
#include <poll.h>
#include <semaphore.h>
#include <sys/epoll.h>
#include <sys/random.h>
#include <sys/resource.h>
#include <sys/select.h>
#include <sys/stat.h>
#include <sys/sysinfo.h>
#include <sys/times.h>
#include <sys/uio.h>
#include <sys/utsname.h>
#include <sys/wait.h>
#include <time.h>
#include <wchar.h>

#define WROTE(p, n) note(LOG_WROTE, p, n, 0)
#define TEXT(p) WROTE(p, strlen(p) + 1)
// `r` is what the library's own gave back. Defined under another name, so that a header that sends one name to another cannot interfere.
#define AFTER(type, name, params, args, ...) HOOK type my_##name params __asm__(#name); type my_##name params { \
    static type (*real) params; if (!real) real = (type (*) params)dlsym(RTLD_NEXT, #name); type r = real args; const int e = errno; __VA_ARGS__; errno = e; return r; }

AFTER(void *, memset, (void *d, int c, size_t n), (d, c, n), WROTE(d, n))
AFTER(void *, memcpy, (void *d, const void *s, size_t n), (d, s, n), WROTE(d, n))
AFTER(void *, memmove, (void *d, const void *s, size_t n), (d, s, n), WROTE(d, n))
AFTER(void *, mempcpy, (void *d, const void *s, size_t n), (d, s, n), WROTE(d, n))
AFTER(void *, memccpy, (void *d, const void *s, int c, size_t n), (d, s, c, n), WROTE(d, r ? (size_t)((char *)r - (char *)d) : n))
HOOK void bzero(void *d, size_t n) { memset(d, 0, n); }
HOOK void explicit_bzero(void *d, size_t n) { memset(d, 0, n); }
AFTER(char *, strcpy, (char *d, const char *s), (d, s), TEXT(d))
AFTER(char *, strncpy, (char *d, const char *s, size_t n), (d, s, n), WROTE(d, n))
AFTER(char *, stpcpy, (char *d, const char *s), (d, s), WROTE(d, r - d + 1))
AFTER(char *, stpncpy, (char *d, const char *s, size_t n), (d, s, n), WROTE(d, n))
#define JOINED(n) do { const size_t added = n; WROTE(d + strlen(d) - added, added + 1); } while (0)
AFTER(char *, strcat, (char *d, const char *s), (d, s), JOINED(strlen(s)))
AFTER(char *, strncat, (char *d, const char *s, size_t n), (d, s, n), JOINED(strnlen(s, n)))
#define CUT(n) if (n) WROTE(d, strnlen(d, n - 1) + 1)
AFTER(size_t, strlcpy, (char *d, const char *s, size_t n), (d, s, n), CUT(n))
AFTER(size_t, strlcat, (char *d, const char *s, size_t n), (d, s, n), CUT(n))
AFTER(wchar_t *, wmemset, (wchar_t *d, wchar_t c, size_t n), (d, c, n), WROTE(d, 4 * n))
AFTER(wchar_t *, wmemcpy, (wchar_t *d, const wchar_t *s, size_t n), (d, s, n), WROTE(d, 4 * n))
AFTER(wchar_t *, wcscpy, (wchar_t *d, const wchar_t *s), (d, s), WROTE(d, 4 * (wcslen(s) + 1)))
AFTER(size_t, mbstowcs, (wchar_t *d, const char *s, size_t n), (d, s, n), if (d && r != (size_t)-1) WROTE(d, 4 * (r < n ? r + 1 : n)))
AFTER(size_t, wcstombs, (char *d, const wchar_t *s, size_t n), (d, s, n), if (d && r != (size_t)-1) WROTE(d, r < n ? r + 1 : n))

static void printed(char *d, size_t room, int r) { if (d && room && r >= 0) WROTE(d, (size_t)r < room ? (size_t)r + 1 : room); }
AFTER(int, vsnprintf, (char *d, size_t n, const char *f, va_list a), (d, n, f, a), printed(d, n, r))
AFTER(int, vsprintf, (char *d, const char *f, va_list a), (d, f, a), printed(d, -1, r))
AFTER(int, vasprintf, (char **d, const char *f, va_list a), (d, f, a), WROTE(d, 8); if (r >= 0) TEXT(*d))
HOOK int snprintf(char *d, size_t n, const char *f, ...) { va_list a; va_start(a, f); const int r = vsnprintf(d, n, f, a); va_end(a); return r; }
HOOK int sprintf(char *d, const char *f, ...) { va_list a; va_start(a, f); const int r = vsprintf(d, f, a); va_end(a); return r; }
HOOK int asprintf(char **d, const char *f, ...) { va_list a; va_start(a, f); const int r = vasprintf(d, f, a); va_end(a); return r; }

AFTER(char *, fgets, (char *d, int n, FILE *f), (d, n, f), if (r) TEXT(d))
AFTER(size_t, fread, (void *d, size_t size, size_t n, FILE *f), (d, size, n, f), if (r) WROTE(d, r * size))
#define LINE WROTE(line, 8); WROTE(room, 8); if (r >= 0) WROTE(*line, r + 1)
AFTER(ssize_t, getline, (char **line, size_t *room, FILE *f), (line, room, f), LINE)
AFTER(ssize_t, getdelim, (char **line, size_t *room, int c, FILE *f), (line, room, c, f), LINE)
#define GOT if (r > 0) WROTE(d, r)
AFTER(ssize_t, read, (int fd, void *d, size_t n), (fd, d, n), GOT)
AFTER(ssize_t, pread, (int fd, void *d, size_t n, off_t at), (fd, d, n, at), GOT)
AFTER(ssize_t, pread64, (int fd, void *d, size_t n, off_t at), (fd, d, n, at), GOT)
AFTER(ssize_t, recv, (int fd, void *d, size_t n, int how), (fd, d, n, how), GOT)
AFTER(ssize_t, getrandom, (void *d, size_t n, unsigned how), (d, n, how), GOT)
AFTER(ssize_t, readlink, (const char *path, char *d, size_t n), (path, d, n), GOT)
static void spread(const struct iovec *v, int n, ssize_t left) { for (int i = 0; i < n && left > 0; left -= v[i++].iov_len) WROTE(v[i].iov_base, (size_t)left < v[i].iov_len ? (size_t)left : v[i].iov_len); }
AFTER(ssize_t, readv, (int fd, const struct iovec *v, int n), (fd, v, n), spread(v, n, r))
AFTER(char *, getcwd, (char *d, size_t n), (d, n), if (r) TEXT(r))
AFTER(char *, realpath, (const char *path, char *d), (path, d), if (r) TEXT(r))

// Numbers in a text, and where they ended.
#define PARSED(type, name) AFTER(type, name, (const char *s, char **end), (s, end), if (end) WROTE(end, 8))
#define PARSED_IN(type, name) AFTER(type, name, (const char *s, char **end, int base), (s, end, base), if (end) WROTE(end, 8)) AFTER(type, __isoc23_##name, (const char *s, char **end, int base), (s, end, base), if (end) WROTE(end, 8))
PARSED(float, strtof)
PARSED(double, strtod)
PARSED(long double, strtold)
PARSED_IN(long, strtol)
PARSED_IN(unsigned long, strtoul)
PARSED_IN(long long, strtoll)
PARSED_IN(unsigned long long, strtoull)
PARSED_IN(intmax_t, strtoimax)
PARSED_IN(uintmax_t, strtoumax)
AFTER(char *, strtok_r, (char *s, const char *by, char **rest), (s, by, rest), WROTE(rest, 8))
AFTER(char *, strsep, (char **rest, const char *by), (rest, by), WROTE(rest, 8))
#define FILLED(type, name, params, args, what) AFTER(type, name, params, args, if (what) WROTE(what, sizeof *(what)))
FILLED(double, modf, (double x, double *whole), (x, whole), whole)
FILLED(float, modff, (float x, float *whole), (x, whole), whole)
FILLED(long double, modfl, (long double x, long double *whole), (x, whole), whole)
FILLED(double, frexp, (double x, int *power), (x, power), power)
FILLED(float, frexpf, (float x, int *power), (x, power), power)
FILLED(double, remquo, (double x, double y, int *q), (x, y, q), q)

// What the system fills in, when it has not failed.
#define ASKED(name, params, args, what) AFTER(int, name, params, args, if (r >= 0 && (what)) WROTE(what, sizeof *(what)))
ASKED(stat, (const char *path, struct stat *s), (path, s), s)
ASKED(lstat, (const char *path, struct stat *s), (path, s), s)
ASKED(fstat, (int fd, struct stat *s), (fd, s), s)
ASKED(fstatat, (int fd, const char *path, struct stat *s, int how), (fd, path, s, how), s)
FILLED(time_t, time, (time_t *t), (t), t)
FILLED(clock_t, times, (struct tms *t), (t), t)
ASKED(gettimeofday, (struct timeval *t, void *z), (t, z), t)
ASKED(clock_gettime, (clockid_t c, struct timespec *t), (c, t), t)
ASKED(clock_getres, (clockid_t c, struct timespec *t), (c, t), t)
FILLED(struct tm *, gmtime_r, (const time_t *t, struct tm *m), (t, m), r)
FILLED(struct tm *, localtime_r, (const time_t *t, struct tm *m), (t, m), r)
FILLED(time_t, mktime, (struct tm *m), (m), m)
AFTER(size_t, strftime, (char *d, size_t n, const char *f, const struct tm *m), (d, n, f, m), if (r) WROTE(d, r + 1))
ASKED(getrusage, (int who, struct rusage *u), (who, u), u)
AFTER(int, mincore, (void *p, size_t n, unsigned char *v), (p, n, v), if (!r) WROTE(v, pages(n) / 4096))
ASKED(getrlimit, (int what, struct rlimit *l), (what, l), l)
ASKED(uname, (struct utsname *u), (u), u)
ASKED(sysinfo, (struct sysinfo *i), (i), i)
#define ENDED if (r > 0 && s) WROTE(s, 4)
AFTER(pid_t, wait, (int *s), (s), ENDED)
AFTER(pid_t, waitpid, (pid_t p, int *s, int how), (p, s, how), ENDED)
AFTER(pid_t, wait4, (pid_t p, int *s, int how, struct rusage *u), (p, s, how, u), ENDED; if (r > 0 && u) WROTE(u, sizeof *u))
AFTER(int, pipe, (int *ends), (ends), if (!r) WROTE(ends, 8))
AFTER(int, pipe2, (int *ends, int how), (ends, how), if (!r) WROTE(ends, 8))
AFTER(int, socketpair, (int a, int b, int c, int *ends), (a, b, c, ends), if (!r) WROTE(ends, 8))
AFTER(int, poll, (struct pollfd *p, nfds_t n, int ms), (p, n, ms), if (r >= 0) WROTE(p, n * sizeof *p))
AFTER(int, epoll_wait, (int fd, struct epoll_event *v, int n, int ms), (fd, v, n, ms), if (r > 0) WROTE(v, r * sizeof *v))
AFTER(int, select, (int n, fd_set *a, fd_set *b, fd_set *c, struct timeval *t), (n, a, b, c, t), if (a) WROTE(a, sizeof *a); if (b) WROTE(b, sizeof *b); if (c) WROTE(c, sizeof *c))
#define PEER(name) AFTER(int, name, (int fd, struct sockaddr *a, socklen_t *n), (fd, a, n), if (r >= 0 && a) { WROTE(a, *n); WROTE(n, 4); })
PEER(accept)
PEER(getsockname)
PEER(getpeername)
AFTER(int, getaddrinfo, (const char *host, const char *port, const struct addrinfo *like, struct addrinfo **list), (host, port, like, list), if (!r) WROTE(list, 8))
AFTER(int, inet_pton, (int kind, const char *s, void *d), (kind, s, d), if (r == 1) WROTE(d, kind == AF_INET ? 4 : 16))
AFTER(const char *, inet_ntop, (int kind, const void *s, char *d, socklen_t n), (kind, s, d, n), if (r) TEXT(d))
ASKED(sigemptyset, (sigset_t *s), (s), s)
ASKED(sigfillset, (sigset_t *s), (s), s)
ASKED(sigaction, (int n, const struct sigaction *a, struct sigaction *old), (n, a, old), old)
ASKED(sigprocmask, (int how, const sigset_t *a, sigset_t *old), (how, a, old), old)
ASKED(pthread_sigmask, (int how, const sigset_t *a, sigset_t *old), (how, a, old), old)
ASKED(pthread_create, (pthread_t *t, const pthread_attr_t *how, void *(*f)(void *), void *arg), (t, how, f, arg), t)
ASKED(pthread_join, (pthread_t t, void **got), (t, got), got)
ASKED(pthread_mutex_init, (pthread_mutex_t *m, const pthread_mutexattr_t *how), (m, how), m)
ASKED(pthread_mutexattr_init, (pthread_mutexattr_t *a), (a), a)
ASKED(pthread_attr_init, (pthread_attr_t *a), (a), a)
ASKED(pthread_rwlock_init, (pthread_rwlock_t *l, const pthread_rwlockattr_t *how), (l, how), l)
ASKED(pthread_cond_init, (pthread_cond_t *c, const pthread_condattr_t *how), (c, how), c)
ASKED(pthread_barrier_init, (pthread_barrier_t *b, const pthread_barrierattr_t *how, unsigned n), (b, how, n), b)
ASKED(sem_init, (sem_t *s, int far, unsigned n), (s, far, n), s)

// C++: the numbers and characters `cin >> x` reads.
#define TAKES(name, type) FILLED(void *, name, (void *in, type *to), (in, to), to)
TAKES(_ZNSirsERi, int)
TAKES(_ZNSirsERj, unsigned)
TAKES(_ZNSirsERl, long)
TAKES(_ZNSirsERm, unsigned long)
TAKES(_ZNSirsERx, long long)
TAKES(_ZNSirsERy, unsigned long long)
TAKES(_ZNSirsERs, short)
TAKES(_ZNSirsERt, unsigned short)
TAKES(_ZNSirsERb, bool)
TAKES(_ZNSirsERf, float)
TAKES(_ZNSirsERd, double)
TAKES(_ZNSirsERe, long double)
TAKES(_ZNSi3getERc, char)
TAKES(_ZStrsIcSt11char_traitsIcEERSt13basic_istreamIT_T0_ES6_RS3_, char)

// A new node of a map, a set or a list: its colour, its neighbours, and zeros for the children it does not have.
AFTER(void *, _ZSt29_Rb_tree_insert_and_rebalancebPSt18_Rb_tree_node_baseS0_RS_, (bool left, void *node, void *parent, void *head), (left, node, parent, head), WROTE(node, 32))
AFTER(void *, _ZNSt8__detail15_List_node_base7_M_hookEPS0_, (void *node, void *next), (node, next), WROTE(node, 16))

// Programs compiled with optimisation call these instead, which look for overflows.
AFTER(void *, __memset_chk, (void *d, int c, size_t n, size_t most), (d, c, n, most), WROTE(d, n))
AFTER(void *, __memcpy_chk, (void *d, const void *s, size_t n, size_t most), (d, s, n, most), WROTE(d, n))
AFTER(void *, __memmove_chk, (void *d, const void *s, size_t n, size_t most), (d, s, n, most), WROTE(d, n))
AFTER(char *, __strcpy_chk, (char *d, const char *s, size_t most), (d, s, most), TEXT(d))
AFTER(char *, __stpcpy_chk, (char *d, const char *s, size_t most), (d, s, most), WROTE(d, r - d + 1))
AFTER(char *, __strncpy_chk, (char *d, const char *s, size_t n, size_t most), (d, s, n, most), WROTE(d, n))
AFTER(char *, __strcat_chk, (char *d, const char *s, size_t most), (d, s, most), JOINED(strlen(s)))
AFTER(char *, __strncat_chk, (char *d, const char *s, size_t n, size_t most), (d, s, n, most), JOINED(strnlen(s, n)))
AFTER(char *, __fgets_chk, (char *d, size_t most, int n, FILE *f), (d, most, n, f), if (r) TEXT(d))
AFTER(size_t, __fread_chk, (void *d, size_t most, size_t size, size_t n, FILE *f), (d, most, size, n, f), if (r) WROTE(d, r * size))
AFTER(ssize_t, __read_chk, (int fd, void *d, size_t n, size_t most), (fd, d, n, most), GOT)
AFTER(int, __vsnprintf_chk, (char *d, size_t n, int flag, size_t most, const char *f, va_list a), (d, n, flag, most, f, a), printed(d, n, r))
AFTER(int, __vsprintf_chk, (char *d, int flag, size_t most, const char *f, va_list a), (d, flag, most, f, a), printed(d, -1, r))
HOOK int __snprintf_chk(char *d, size_t n, int flag, size_t most, const char *f, ...) { va_list a; va_start(a, f); const int r = my___vsnprintf_chk(d, n, flag, most, f, a); va_end(a); return r; }
HOOK int __sprintf_chk(char *d, int flag, size_t most, const char *f, ...) { va_list a; va_start(a, f); const int r = my___vsprintf_chk(d, flag, most, f, a); va_end(a); return r; }

// scanf writes through the pointers it is given: as many as it converted, each as wide as its conversion says.
static void scanned(const char *f, va_list ap, int got) {
    while (got > 0 && *f) {
        if (*f++ != '%') continue;
        if (*f == '%') { f++; continue; }
        bool skip = false, made = false, text = false; size_t size = 4, width = 0;
        if (*f == '*') skip = true, f++;
        while (*f >= '0' && *f <= '9') width = width * 10 + *f++ - '0';
        if (*f == 'm') made = true, f++;   // it finds room for the text itself
        const bool wide = *f == 'l';
        if (*f == 'h') { size = 2; if (*++f == 'h') size = 1, f++; } else if (*f == 'l') { size = 8; if (*++f == 'l') f++; } else if (*f == 'L') size = 16, f++; else if (*f == 'j' || *f == 'z' || *f == 't') size = 8, f++;
        if (*f == '[') { f += f[1] == '^' ? 2 : 1; if (*f == ']') f++; while (*f && *f != ']') f++; text = true; } else if (*f == 's') text = true; else if (*f == 'c') size = (wide ? 4 : 1) * (width ? width : 1); else if (*f == 'p') size = 8;
        const char kind = *f; if (*f) f++;
        if (skip) continue;
        void *p = va_arg(ap, void *); if (made) { WROTE(p, 8); p = *(void **)p; }
        WROTE(p, !text ? size : wide ? 4 * (wcslen(p) + 1) : strlen(p) + 1); if (kind != 'n') got--;
    }
}
// Three names each: which one a program calls depends on the C it was compiled as.
#define SCAN_AS(name, real, type, from, head) extern __attribute__((weak)) int real_##name(type, const char *, va_list) __asm__(#real); HOOK int my_##name head __asm__(#name); \
    int my_##name head { va_list a, b; va_start(a, f); va_copy(b, a); const int got = real_##name(from, f, a), e = errno; scanned(f, b, got); errno = e; va_end(a); va_end(b); return got; }
#define SCAN(name, real, type, from, head) SCAN_AS(name, real, type, from, head) SCAN_AS(__isoc99_##name, __isoc99_##real, type, from, head) SCAN_AS(__isoc23_##name, __isoc23_##real, type, from, head)
SCAN(scanf, vfscanf, FILE *, stdin, (const char *f, ...))
SCAN(fscanf, vfscanf, FILE *, s, (FILE *s, const char *f, ...))
SCAN(sscanf, vsscanf, const char *, s, (const char *s, const char *f, ...))
