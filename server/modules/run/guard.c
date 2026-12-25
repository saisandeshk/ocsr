// Runs one program for ocsr and says exactly how it went. Compiled once by guard.ts.
//
//   guard -o report [-n name] [-i stdin-file] [-m limit-kb] [-w gdb-script] [-s] program args…
//   guard -k program args…          only the limits below, and becomes the program: for debuggers and test runners
//
// It is the program's parent, so it knows the true exit status, time and peak memory. Everything the program starts
// is its descendant (orphans come back to it), so nothing outlives the run. With -w it also watches for a deadly
// signal: the program is held where it stands and gdb reads the frames from it, with no second run and no core file. -s: the same addresses in every run.
#define _GNU_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/audit.h>
#include <linux/filter.h>
#include <linux/seccomp.h>
#include <signal.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/personality.h>
#include <sys/prctl.h>
#include <sys/ptrace.h>
#include <sys/resource.h>
#include <sys/syscall.h>
#include <sys/time.h>
#include <sys/wait.h>
#include <termios.h>
#include <time.h>
#include <unistd.h>

static volatile sig_atomic_t stop_asked, ticked;
static pid_t child;
static int crash_signal, crash_code;
static unsigned long long crash_addr;
static const char *why = "";

static void on_stop(int s) { stop_asked = s; }
static void on_tick(int s) { (void)s; ticked = 1; }
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1e3 + t.tv_nsec / 1e6; }

static long number_in(const char *path, const char *key)   // "Pss:   123 kB", or the first number when key is empty
{
    char line[256]; long n = 0; FILE *f = fopen(path, "r");
    if (!f) return 0;
    while (fgets(line, sizeof line, f)) if (!strncmp(line, key, strlen(key))) { sscanf(line + strlen(key), "%ld", &n); break; }
    fclose(f);
    return n;
}

// Calls f for every living descendant of pid, deepest first.
static void each_below(pid_t pid, void (*f)(pid_t))
{
    char path[400]; snprintf(path, sizeof path, "/proc/%d/task", pid);
    DIR *d = opendir(path); struct dirent *e;
    if (!d) return;
    while ((e = readdir(d))) {
        if (e->d_name[0] == '.') continue;
        snprintf(path, sizeof path, "/proc/%d/task/%s/children", pid, e->d_name);
        FILE *k = fopen(path, "r"); int kid;
        if (!k) continue;
        while (fscanf(k, "%d", &kid) == 1) { each_below(kid, f); f(kid); }
        fclose(k);
    }
    closedir(d);
}

static long sum_kb; static int exact;
static void add_memory(pid_t p)
{
    char path[64]; long size, resident = 0;
    if (exact) { snprintf(path, sizeof path, "/proc/%d/smaps_rollup", p); sum_kb += number_in(path, "Pss:"); return; }
    snprintf(path, sizeof path, "/proc/%d/statm", p); FILE *f = fopen(path, "r");
    if (!f) return;
    if (fscanf(f, "%ld %ld", &size, &resident) == 2) sum_kb += resident * (sysconf(_SC_PAGESIZE) / 1024);
    fclose(f);
}
// Forked processes share pages, so the quick sum can count them twice. Only when it is too high is the exact one worth its cost.
static long memory(void) { exact = 0; sum_kb = 0; each_below(getpid(), add_memory); return sum_kb; }
static long memory_exactly(void) { exact = 1; sum_kb = 0; each_below(getpid(), add_memory); return sum_kb; }

static void kill_one(pid_t p) { kill(p, SIGKILL); }
static void kill_everything(void)
{
    if (child > 0) kill(-child, SIGKILL);
    for (int i = 0; i < 400; i++) {
        each_below(getpid(), kill_one);
        int st; pid_t p;
        while ((p = waitpid(-1, &st, WNOHANG | __WALL)) > 0) if (WIFSTOPPED(st)) kill(p, SIGKILL);
        if (p < 0) return;
        usleep(500);
    }
}

static int is_default(pid_t p, int sig)   // neither caught nor ignored
{
    char path[64], line[256]; unsigned long long caught = 0, ignored = 0;
    snprintf(path, sizeof path, "/proc/%d/status", p); FILE *f = fopen(path, "r");
    if (!f) return 1;
    while (fgets(line, sizeof line, f)) { sscanf(line, "SigCgt: %llx", &caught); sscanf(line, "SigIgn: %llx", &ignored); }
    fclose(f);
    return !((caught | ignored) >> (sig - 1) & 1);
}

// The thread p is about to die. Leave the whole program standing, let gdb look, then end it.
static void crashed(pid_t p, int sig, const char *script)
{
    siginfo_t si; memset(&si, 0, sizeof si); ptrace(PTRACE_GETSIGINFO, p, 0, &si);
    crash_signal = sig; crash_code = si.si_code; crash_addr = (unsigned long long)(size_t)si.si_addr;
    char path[64], pid[16], lwp[16], addr[32]; snprintf(path, sizeof path, "/proc/%d/task", child);
    DIR *d = opendir(path); struct dirent *e;
    while (d && (e = readdir(d))) {
        pid_t t = atoi(e->d_name); int st;
        if (t <= 0 || t == p || ptrace(PTRACE_INTERRUPT, t, 0, 0)) continue;
        if (waitpid(t, &st, __WALL) == t && WIFSTOPPED(st)) ptrace(PTRACE_DETACH, t, 0, 0);
    }
    if (d) closedir(d);
    ptrace(PTRACE_DETACH, p, 0, SIGSTOP);
    snprintf(pid, sizeof pid, "%d", child); snprintf(lwp, sizeof lwp, "%d", p); snprintf(addr, sizeof addr, "%llu", crash_addr);
    pid_t g = fork();
    if (!g) {
        setsid(); int n = open("/dev/null", O_RDWR); dup2(n, 0); dup2(n, 1); dup2(n, 2);
        signal(SIGALRM, SIG_DFL); alarm(6); setenv("OCSR_LWP", lwp, 1); setenv("OCSR_ADDR", addr, 1);
        execlp("gdb", "gdb", "-nx", "-q", "-batch", "-iex", "set debuginfod enabled off", "-iex", "set print thread-events off", "-p", pid, "-x", script, (char *)0);
        _exit(127);
    }
    while (g > 0 && waitpid(g, 0, 0) < 0 && errno == EINTR && !stop_asked) ;
    kill(-child, SIGKILL); kill(child, SIGKILL);
}

// Starts a program exactly as the lessons were recorded. What the kernel puts above the stack (the environment, and the path the
// program was started by) decides where the stack begins, so with the same bytes there, every address is the one in the lesson.
static void as_recorded(const char *file, char **argv, const char *home, int itself)
{
    clearenv(); setenv("PWD", home, 1); setenv("TZ", "UTC", 1); setenv("HOME", home, 1); setenv("LANG", "C.UTF-8", 1); setenv("TERM", "dumb", 1); setenv("SHLVL", "0", 1); setenv("LC_ALL", "C.UTF-8", 1); setenv("PATH", "/usr/local/bin:/usr/bin:/bin", 1);
    if (!itself) return;                // a script: what it starts gets this environment from the shell
    int f = open(file, O_RDONLY | O_CLOEXEC), at = f < 0 ? -1 : fcntl(f, F_DUPFD_CLOEXEC, 9);
    setenv("_", "/usr/bin/exec", 1);    // three letters shorter than setarch, for /dev/fd/9 is three longer than ./prog
    if (at == 9) execveat(at, "", argv, environ, AT_EMPTY_PATH);
}

// kill(-1, …) goes to every process of this user: the desk, and whatever else has been running here for days. -1 is also what fork returns
// when it fails. The kernel stops the program at such a call (SIGSYS), so that nobody is sent anything and the line is known. The desk,
// what started it and what watches over the program cannot be signalled at all. This holds for whatever the program starts, in any language.
#ifndef EVERYBODY
#define EVERYBODY -1    // its test puts a process there that does not exist: nobody should try this one out
#endif
static void harmless(pid_t desk, pid_t watch)
{
#if defined __x86_64__
    enum { HERE = AUDIT_ARCH_X86_64 };
#elif defined __aarch64__
    enum { HERE = AUDIT_ARCH_AARCH64 };
#elif defined __riscv && __riscv_xlen == 64
    enum { HERE = AUDIT_ARCH_RISCV64 };
#else
    enum { HERE = 0 }; return;
#endif
    char path[64]; snprintf(path, sizeof path, "/proc/%d/status", desk); long over = number_in(path, "PPid:");
    #define LOAD(field) BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, field))
    #define IS(value, yes, no) BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, (unsigned)(value), yes, no)
    #define SAY(what) BPF_STMT(BPF_RET | BPF_K, what)
    struct sock_filter rules[] = {
        /*  0 */ LOAD(arch), IS(HERE, 0, 2),
        /*  2 */ LOAD(nr), IS(SYS_kill, 3, 11),
        /*  4 */ IS(AUDIT_ARCH_I386, 0, 10),            // gcc -m32
        /*  5 */ LOAD(nr), IS(37, 0, 8),
        /*  7 */ LOAD(args[1]), IS(0, 6, 0),            // signal 0 only asks whether somebody is there
        /*  9 */ LOAD(args[0]), IS(EVERYBODY, 5, 0),
        /* 11 */ IS(desk, 2, 0),
        /* 12 */ IS(watch, 1, 0),
        /* 13 */ IS(over > 1 ? over : 1, 0, 1),
        /* 14 */ SAY(SECCOMP_RET_ERRNO | EPERM),
        /* 15 */ SAY(SECCOMP_RET_ALLOW),
        /* 16 */ SAY(SECCOMP_RET_TRAP),
    };
    struct sock_fprog all = { sizeof rules / sizeof *rules, rules };
    if (!prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0)) prctl(PR_SET_SECCOMP, SECCOMP_MODE_FILTER, &all);
}
static void limits(pid_t desk, pid_t watch)
{
    // A fork bomb runs into this. The limit counts every task of this user, so it starts from how many there are now.
    long tasks = 0; FILE *f = fopen("/proc/loadavg", "r"); if (f) { if (fscanf(f, "%*f %*f %*f %*d/%ld", &tasks) != 1) tasks = 0; fclose(f); }
    struct rlimit r; if (tasks && !getrlimit(RLIMIT_NPROC, &r)) { rlim_t most = tasks + 2048; if (r.rlim_cur == RLIM_INFINITY || r.rlim_cur > most) { r.rlim_cur = most; setrlimit(RLIMIT_NPROC, &r); } }
    // One byte: the kernel's way of saying "no core, and do not start the crash reporter either".
    struct rlimit core = { 1, 1 }; setrlimit(RLIMIT_CORE, &core);
    harmless(desk, watch);
}

int main(int argc, char **argv)
{
    const char *report = 0, *input = 0, *script = 0, *lesson = 0; char *name = 0; long limit = 0; int o, still = 0, only = 0; pid_t desk = getppid();
    while ((o = getopt(argc, argv, "+o:n:i:m:w:l:sk")) > 0) switch (o) { case 'k': only = 1; break; case 'o': report = optarg; break; case 'n': name = optarg; break; case 'i': input = optarg; break; case 'm': limit = atol(optarg); break; case 'w': script = optarg; break; case 'l': lesson = optarg; still = 1; break; case 's': still = 1; break; default: return 2; }
    if (optind >= argc) return 2;
    if (only) { limits(desk, desk); execvp(argv[optind], argv + optind); return errno == ENOENT ? 127 : 126; }

    prctl(PR_SET_CHILD_SUBREAPER, 1); prctl(PR_SET_PDEATHSIG, SIGTERM);
    struct sigaction a = { .sa_handler = on_stop };
    sigaction(SIGTERM, &a, 0); sigaction(SIGHUP, &a, 0); a.sa_handler = on_tick; sigaction(SIGALRM, &a, 0);
    signal(SIGTTOU, SIG_IGN); signal(SIGINT, SIG_IGN); signal(SIGQUIT, SIG_IGN);

    // Ctrl+Z would leave a stopped program with no shell to wake it.
    struct termios t; if (!tcgetattr(0, &t)) { t.c_cc[VSUSP] = _POSIX_VDISABLE; tcsetattr(0, TCSANOW, &t); }

    int ready[2]; if (pipe2(ready, O_CLOEXEC)) return 2;
    int failed[2]; if (pipe2(failed, O_CLOEXEC)) return 2;
    child = fork();
    if (child < 0) return 2;
    if (!child) {
        char c; setpgid(0, 0); close(ready[1]); prctl(PR_SET_PDEATHSIG, SIGKILL);
        signal(SIGTTOU, SIG_DFL); signal(SIGINT, SIG_DFL); signal(SIGQUIT, SIG_DFL); signal(SIGTERM, SIG_DFL); signal(SIGHUP, SIG_DFL); signal(SIGALRM, SIG_DFL);
        if (input) { int f = open(input, O_RDONLY); if (f >= 0) { dup2(f, 0); close(f); } }
        prctl(PR_SET_PTRACER, PR_SET_PTRACER_ANY); if (still) personality(ADDR_NO_RANDOMIZE);
        while (read(ready[0], &c, 1) < 0 && errno == EINTR) ;
        limits(desk, getppid());
        // What the program believes it is called: ./list, not the name of a file in our cache.
        const char *file = argv[optind]; if (name) argv[optind] = name;
        unsetenv("OCSR_WHERE"); unsetenv("OCSR_DIR");       // between us and the debugger's script
        if (lesson) as_recorded(file, argv + optind, lesson, !!name);
        execvp(file, argv + optind);
        int e = errno; if (write(failed[1], &e, sizeof e) < 0) _exit(126);
        _exit(127);
    }
    setpgid(child, child); tcsetpgrp(0, child); close(ready[0]); close(failed[1]);
    if (script && ptrace(PTRACE_SEIZE, child, 0, PTRACE_O_EXITKILL | PTRACE_O_TRACECLONE)) script = 0;
    double began = now(), ended = 0; close(ready[1]);
    int cannot = 0; if (read(failed[0], &cannot, sizeof cannot) != sizeof cannot) cannot = 0; else why = "start";

    struct itimerval every = { { 0, 50000 }, { 0, 50000 } }; if (limit) setitimer(ITIMER_REAL, &every, 0);
    int st = 0; struct rusage ru; memset(&ru, 0, sizeof ru); double asked = 0; long peak = 0;
    for (;;) {
        if (stop_asked && !asked) {
            asked = now(); why = "stopped"; every.it_value.tv_usec = 20000; setitimer(ITIMER_REAL, &every, 0);
            kill(-child, stop_asked == SIGHUP ? SIGKILL : SIGTERM); kill(-child, SIGCONT);
        }
        if (ticked) {
            ticked = 0; long kb = memory(); if (kb > peak) peak = kb;
            if (asked && now() - asked > 400) kill(-child, SIGKILL);
            else if (limit && kb > limit && memory_exactly() > limit) { why = "memory"; kill(-child, SIGKILL); each_below(getpid(), kill_one); }
        }
        pid_t p = wait4(-1, &st, __WALL, &ru);
        if (p < 0) { if (errno == EINTR) continue; break; }
        if (WIFSTOPPED(st)) {
            int sig = WSTOPSIG(st), event = st >> 16;
            if (event == PTRACE_EVENT_STOP) ptrace(sig == SIGSTOP || sig == SIGTSTP || sig == SIGTTIN || sig == SIGTTOU ? PTRACE_LISTEN : PTRACE_CONT, p, 0, 0);
            else if (event) ptrace(PTRACE_CONT, p, 0, 0);
            else if ((sig == SIGSEGV || sig == SIGBUS || sig == SIGFPE || sig == SIGILL || sig == SIGABRT || sig == SIGTRAP || sig == SIGSYS) && !*why && is_default(p, sig)) { ended = now(); crashed(p, sig, script); }
            else ptrace(PTRACE_CONT, p, 0, sig);
            continue;
        }
        if (p == child) break;
    }
    if (!ended) ended = now();
    signal(SIGALRM, SIG_IGN); kill_everything();

    int signo = crash_signal ? crash_signal : WIFSIGNALED(st) ? WTERMSIG(st) : 0, code = WIFEXITED(st) ? WEXITSTATUS(st) : -1;
    if (ru.ru_maxrss > peak) peak = ru.ru_maxrss;
    FILE *f = report ? fopen(report, "w") : 0;
    if (f) {
        fprintf(f, "{\"code\":%d,\"signal\":%d,\"why\":\"%s\",\"errno\":%d,\"ms\":%.3f,\"cpuMs\":%.3f,\"peakKb\":%ld,\"sicode\":%d,\"addr\":\"%llx\"}\n", code, signo, why, cannot, ended - began,
            ru.ru_utime.tv_sec * 1e3 + ru.ru_utime.tv_usec / 1e3 + ru.ru_stime.tv_sec * 1e3 + ru.ru_stime.tv_usec / 1e3, peak, crash_code, crash_addr);
        fclose(f);
    }
    return signo ? 128 + signo : code;
}
