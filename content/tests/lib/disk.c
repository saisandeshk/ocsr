/* disk: runs a program and sees every change that it makes to files, in whatever language it is written.

       disk <log> <stop> <mode> program arguments...

   log   a file that gets a line for each change: what, the path, and a second path or a number, with tabs between.
   stop  the number of the change at which the program is killed (0: never). That one does not happen, but of a write the
         first half does. This program then ends with status 99.
   mode  "-", or what goes wrong: "sync" (fsync and fdatasync fail), "write" (writing fails), "rename" (that fails),
         "short" (each write takes only half of the bytes, which is allowed at any time).

   Otherwise it ends as the program did. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <signal.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ptrace.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/uio.h>
#include <sys/user.h>
#include <sys/wait.h>
#include <unistd.h>

#ifndef __x86_64__
#error "disk.c knows the registers of x86-64 only"
#endif

static FILE *out;
static long stop, count;
static const char *mode;
static pid_t last;                                    /* whose half write is the last thing that happens */
static struct { pid_t pid; int error; } failing[256]; /* threads in a call that is not made */

static void set(pid_t p, size_t at, long long value) { ptrace(PTRACE_POKEUSER, p, at, value); }
#define REGISTER(name) offsetof(struct user_regs_struct, name)

static void text(pid_t p, unsigned long long from, char *to)
{
    size_t n = 0;
    for (; n < PATH_MAX - 1; n++) {
        struct iovec here = { to + n, 1 }, there = { (void *)(from + n), 1 };
        if (process_vm_readv(p, &here, 1, &there, 1, 0) != 1 || !to[n]) break;
    }
    to[n] = 0;
}
/* The path behind a descriptor, if it is a file or a directory. */
static bool opened(pid_t p, int fd, char *to)
{
    char link[64];
    struct stat st;
    snprintf(link, sizeof link, "/proc/%d/fd/%d", (int)p, fd);
    ssize_t n = readlink(link, to, PATH_MAX - 1);
    if (n < 0 || stat(link, &st) || !(S_ISREG(st.st_mode) || S_ISDIR(st.st_mode))) return false;
    to[n] = 0;
    return true;
}
/* The path that a call was given, made absolute. */
static void named(pid_t p, int dir, unsigned long long at, char *to)
{
    char path[PATH_MAX], link[64], base[PATH_MAX] = "";
    text(p, at, path);
    if (path[0] != '/') {
        if (dir == AT_FDCWD) snprintf(link, sizeof link, "/proc/%d/cwd", (int)p);
        else snprintf(link, sizeof link, "/proc/%d/fd/%d", (int)p, dir);
        ssize_t n = readlink(link, base, sizeof base - 1);
        base[n > 0 ? n : 0] = 0;
    }
    snprintf(to, PATH_MAX, "%s%s%s", base, *base ? "/" : "", path);
}

/* What a call is about to change: false when it changes nothing on the disk. */
struct change { const char *what; char path[PATH_MAX], to[PATH_MAX]; int length; /* the number of the argument with the bytes, or -1 */ };
static bool changes(pid_t p, unsigned long long nr, const __uint64_t *a, struct change *c)
{
    int flags = -1, dir = AT_FDCWD;
    unsigned long long path = 0;
    struct stat st;
    c->to[0] = 0, c->length = -1;
    switch (nr) {
    case SYS_write: case SYS_pwrite64: c->length = 2; /* fall through */
    case SYS_writev: case SYS_pwritev: case SYS_pwritev2: case SYS_sendfile:
        snprintf(c->to, sizeof c->to, "%llu", c->length < 0 ? 0 : (unsigned long long)a[2]);
        return c->what = "write", opened(p, (int)a[0], c->path);
    case SYS_copy_file_range: return c->what = "write", opened(p, (int)a[2], c->path);
    case SYS_ftruncate: snprintf(c->to, sizeof c->to, "%llu", (unsigned long long)a[1]); return c->what = "truncate", opened(p, (int)a[0], c->path);
    case SYS_truncate: snprintf(c->to, sizeof c->to, "%llu", (unsigned long long)a[1]); return c->what = "truncate", named(p, AT_FDCWD, a[0], c->path), true;
    case SYS_fsync: case SYS_fdatasync: return c->what = "sync", opened(p, (int)a[0], c->path);
    case SYS_unlink: return c->what = "unlink", named(p, AT_FDCWD, a[0], c->path), true;
    case SYS_unlinkat: return c->what = "unlink", named(p, (int)a[0], a[1], c->path), true;
    case SYS_rename: return c->what = "rename", named(p, AT_FDCWD, a[0], c->path), named(p, AT_FDCWD, a[1], c->to), true;
    case SYS_renameat: case SYS_renameat2: return c->what = "rename", named(p, (int)a[0], a[1], c->path), named(p, (int)a[2], a[3], c->to), true;
    case SYS_open: path = a[0], flags = (int)a[1]; break;
    case SYS_openat: dir = (int)a[0], path = a[1], flags = (int)a[2]; break;
    case SYS_creat: path = a[0], flags = O_CREAT | O_TRUNC; break;
    }
    if (flags < 0 || !(flags & (O_CREAT | O_TRUNC)) || (flags & O_TMPFILE) == O_TMPFILE) return false;
    named(p, dir, path, c->path);
    bool there = stat(c->path, &st) == 0;
    if (there ? !(flags & O_TRUNC) || !S_ISREG(st.st_mode) || st.st_size == 0 : !(flags & O_CREAT)) return false;
    return c->what = there ? "truncate" : "create", true;
}

static void enter(pid_t p, const struct __ptrace_syscall_info *i)
{
    static struct change c;
    if (!changes(p, i->entry.nr, i->entry.args, &c)) return;
    fprintf(out, "%s\t%s\t%s\n", c.what, c.path, c.to), fflush(out);
    unsigned long long n = c.length < 0 ? 0 : i->entry.args[c.length];
    if (++count == stop) {
        if (n < 2) exit(99); /* and with this one the program, too */
        last = p, set(p, REGISTER(rdx), (long long)(n / 2));
    } else if (!strcmp(mode, "short") && n > 1)
        set(p, REGISTER(rdx), (long long)(n / 2));
    else if (!strcmp(mode, c.what))
        for (int k = 0; k < 256; k++)
            if (!failing[k].pid) {
                failing[k].pid = p, failing[k].error = !strcmp(mode, "write") ? ENOSPC : EIO;
                set(p, REGISTER(orig_rax), -1); /* no call has this number */
                break;
            }
}
static void leave(pid_t p)
{
    if (p == last) exit(99);
    for (int k = 0; k < 256; k++)
        if (failing[k].pid == p) failing[k].pid = 0, set(p, REGISTER(rax), -failing[k].error);
}

int main(int argc, char **argv)
{
    if (argc < 5 || !(out = fopen(argv[1], "we"))) return 98;
    stop = atol(argv[2]), mode = argv[3];
    pid_t child = fork();
    if (!child) {
        ptrace(PTRACE_TRACEME, 0, 0, 0);
        raise(SIGSTOP);
        execv(argv[4], argv + 4);
        _exit(98);
    }
    int st, end = 0;
    waitpid(child, &st, 0);
    /* EXITKILL: when this program ends, so do all that it watches. */
    if (ptrace(PTRACE_SETOPTIONS, child, 0, PTRACE_O_EXITKILL | PTRACE_O_TRACESYSGOOD | PTRACE_O_TRACECLONE | PTRACE_O_TRACEFORK | PTRACE_O_TRACEVFORK)) return kill(child, SIGKILL), 98;
    ptrace(PTRACE_SYSCALL, child, 0, 0);
    for (pid_t p; (p = waitpid(-1, &st, __WALL)) > 0;) {
        if (!WIFSTOPPED(st)) {
            if (p == child) end = st;
            continue;
        }
        int sig = WSTOPSIG(st);
        if (sig == (SIGTRAP | 0x80)) {
            struct __ptrace_syscall_info i;
            if (ptrace(PTRACE_GET_SYSCALL_INFO, p, sizeof i, &i) > 0) {
                if (i.op == PTRACE_SYSCALL_INFO_ENTRY) enter(p, &i);
                if (i.op == PTRACE_SYSCALL_INFO_EXIT) leave(p);
            }
            sig = 0;
        } else if (sig == SIGTRAP || sig == SIGSTOP) sig = 0; /* a new thread or process, which is watched, too */
        ptrace(PTRACE_SYSCALL, p, 0, sig);
    }
    if (WIFSIGNALED(end)) signal(WTERMSIG(end), SIG_DFL), raise(WTERMSIG(end));
    return WEXITSTATUS(end);
}
