import signal
import subprocess
import time

import pytest

from serving import Output, Program, preload, run

# Every call in which a program can wait. When its turn comes, the signal is sent right before the program goes to sleep.
RIGHT_BEFORE_THE_WAIT = r"""
#include <poll.h>
#include <signal.h>
#include <stdlib.h>
#include <sys/epoll.h>
#include <sys/select.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>
static void now(void) { static int calls; if (++calls == 1) kill(getpid(), atoi(getenv("SIGNAL"))); }
int nanosleep(const struct timespec *a, struct timespec *b) { REAL(nanosleep); now(); return real(a, b); }
int clock_nanosleep(clockid_t c, int f, const struct timespec *a, struct timespec *b) { REAL(clock_nanosleep); now(); return real(c, f, a, b); }
int usleep(useconds_t n) { REAL(usleep); now(); return real(n); }
unsigned sleep(unsigned n) { REAL(sleep); now(); return real(n); }
int pause(void) { REAL(pause); now(); return real(); }
int sigsuspend(const sigset_t *s) { REAL(sigsuspend); now(); return real(s); }
int sigwait(const sigset_t *s, int *n) { REAL(sigwait); now(); return real(s, n); }
int sigwaitinfo(const sigset_t *s, siginfo_t *i) { REAL(sigwaitinfo); now(); return real(s, i); }
int sigtimedwait(const sigset_t *s, siginfo_t *i, const struct timespec *t) { REAL(sigtimedwait); now(); return real(s, i, t); }
int poll(struct pollfd *p, nfds_t n, int t) { REAL(poll); now(); return real(p, n, t); }
int ppoll(struct pollfd *p, nfds_t n, const struct timespec *t, const sigset_t *s) { REAL(ppoll); now(); return real(p, n, t, s); }
int select(int n, fd_set *r, fd_set *w, fd_set *e, struct timeval *t) { REAL(select); now(); return real(n, r, w, e, t); }
int pselect(int n, fd_set *r, fd_set *w, fd_set *e, const struct timespec *t, const sigset_t *s) { REAL(pselect); now(); return real(n, r, w, e, t, s); }
int epoll_wait(int f, struct epoll_event *e, int n, int t) { REAL(epoll_wait); now(); return real(f, e, n, t); }
int epoll_pwait(int f, struct epoll_event *e, int n, int t, const sigset_t *s) { REAL(epoll_pwait); now(); return real(f, e, n, t, s); }
ssize_t read(int f, void *b, size_t n) { REAL(read); struct stat s; if (!fstat(f, &s) && !S_ISREG(s.st_mode)) now(); return real(f, b, n); }
"""

NEVER = 1_000_000  # milliseconds. No test waits so long.


class Worker(Program):
    """The worker and its file."""

    def __init__(self, file, interval, **more):
        self.file = file
        self.set(interval)
        super().__init__(file, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **more)
        self.out, self.err = Output(self.p.stdout), Output(self.p.stderr)

    def set(self, interval):
        self.file.write_text(f"{interval}\n")

    def signal(self, number):
        self.p.send_signal(number)

    def reload(self, interval):
        self.set(interval)
        self.signal(signal.SIGHUP)

    def until_working(self, times):
        for _ in range(times):
            assert self.out.line() == "working"


@pytest.fixture
def worker(tmp_path):
    return lambda interval, **more: Worker(tmp_path / "interval.txt", interval, **more)


def test_it_says_its_interval_and_works(worker):
    with worker(5) as w:
        assert w.out.line() == "interval 5"
        w.until_working(3)


def test_it_works_once_in_every_interval(worker):
    began = time.monotonic()
    with worker(60) as w:
        assert w.out.line() == "interval 60"
        w.until_working(5)
        took = time.monotonic() - began
        assert took > 4 * 0.06, "seconds were enough for five lines"


def test_after_sighup_the_new_interval_counts(worker):
    with worker(10) as w:
        assert w.out.line() == "interval 10"
        w.until_working(2)
        w.reload(NEVER)
        w.out.skip("working")
        assert w.out.line() == f"interval {NEVER}"
        assert w.out.is_silent(0.1), "it still works in the old interval"


def test_a_long_interval_does_not_have_to_pass_first(worker):
    with worker(NEVER) as w:
        assert w.out.line() == f"interval {NEVER}"
        w.reload(5)
        assert w.out.line() == "interval 5"
        w.until_working(2)


def test_it_can_be_reloaded_again_and_again(worker):
    with worker(NEVER) as w:
        w.out.line()
        for interval in range(NEVER - 20, NEVER):
            w.reload(interval)
            assert w.out.line() == f"interval {interval}"
        assert w.is_running()


def test_sigterm_ends_it_with_status_0(worker):
    with worker(5) as w:
        w.out.line()
        w.until_working(1)
        w.signal(signal.SIGTERM)
        w.out.skip("working")
        assert w.out.line() == "stopped"
        assert w.status() == 0
        assert w.out.rest() == []


def test_sigterm_does_not_wait_for_the_interval(worker):
    with worker(NEVER) as w:
        w.out.line()
        w.signal(signal.SIGTERM)
        assert w.out.line() == "stopped"
        assert w.status() == 0


@pytest.mark.parametrize("broken", ["", "soon", "0", "-5", "1000001"], ids=["empty", "a word", "zero", "negative", "too large"])
def test_a_broken_file_does_not_stop_it(worker, broken):
    with worker(20) as w:
        w.out.line()
        w.reload(broken)
        assert w.err.line() != ""
        w.until_working(2)
        w.reload(30)
        w.out.skip("working")
        assert w.out.line() == "interval 30"


def test_a_file_that_is_gone_does_not_stop_it(worker):
    with worker(20) as w:
        w.out.line()
        w.file.unlink()
        w.signal(signal.SIGHUP)
        assert w.err.line() != ""
        w.until_working(2)


def test_without_an_interval_it_does_not_start(tmp_path):
    for args in [tmp_path / "nothing.txt"], [tmp_path]:
        r = run(*args)
        assert (r.returncode, r.stdout) == (1, b"")
        assert r.stderr != b""


def test_after_many_signals_the_last_interval_counts(worker):
    with worker(NEVER) as w:
        w.out.line()
        for interval in range(NEVER - 200, NEVER + 1):
            w.reload(interval)
        while w.out.line() != f"interval {NEVER}":
            pass
        assert w.is_running()


@pytest.mark.parametrize("number, answer", [(signal.SIGHUP, f"interval {NEVER}"), (signal.SIGTERM, "stopped")], ids=["SIGHUP", "SIGTERM"])
def test_a_signal_right_before_the_wait_is_not_missed(worker, number, answer):
    with worker(NEVER, env={**preload("before", RIGHT_BEFORE_THE_WAIT), "SIGNAL": str(int(number))}) as w:
        assert w.out.line() == f"interval {NEVER}"
        assert w.out.line() == answer


def test_it_sleeps_between_the_lines(worker):
    with worker(NEVER) as w:
        w.out.line()
        assert w.busy(0.2) < 0.4, "of the time the worker kept the processor busy"
        assert w.is_running()
