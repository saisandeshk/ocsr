import signal
import time

import pytest
from serving import Printer, fail, preload, run

LONG = 600000  # ten minutes. Nothing may wait for its end.


@pytest.fixture
def config(tmp_path):
    return tmp_path / "interval.txt"


def begins(worker, interval):
    worker.says(f"interval {interval}", when="At the start: ")


def says(worker, want, when):
    worker.says(want, when=f"{when}: ")


def reload(worker, config, text, interval, when="After a change of the file and a SIGHUP"):
    config.write_text(text)
    worker.signal(signal.SIGHUP)
    says(worker, f"interval {interval}", when)


def stop(worker):
    worker.signal(signal.SIGTERM)
    says(worker, "stopped", "After a SIGTERM")
    worker.ends(0)


def test_a_status_after_each_interval(config):
    config.write_text("60\n")
    with Printer(config) as worker:
        begins(worker, 60)
        start = time.monotonic()
        for i in range(1, 6):
            says(worker, f"status {i}", "After an interval")
        took = time.monotonic() - start
        if not 0.24 < took < 1.5:
            fail(f"Five intervals of 60 ms took {took * 1000:.0f} ms.")


def test_no_status_before_the_interval_is_over(config):
    config.write_text(f"{LONG}\n")
    with Printer(config) as worker:
        begins(worker, LONG)
        worker.silent(0.2, "The interval is ten minutes, but there is a line right away")


def test_sigterm_ends_the_worker_at_once(config):
    config.write_text(f"{LONG}\n")
    with Printer(config) as worker:
        begins(worker, LONG)
        worker.asleep()
        stop(worker)


def test_sighup_changes_the_interval_at_once(config):
    config.write_text(f"{LONG}\n")
    with Printer(config) as worker:
        begins(worker, LONG)
        worker.asleep()
        reload(worker, config, "20\n", 20)
        for i in range(1, 4):
            says(worker, f"status {i}", "After an interval of 20 ms")
        config.write_text(f"{LONG}\n")
        reload_until(worker, LONG)
        worker.silent(0.2, "The interval is ten minutes again, but there is a line")


def reload_until(worker, interval):
    """A reload while there may be status lines on their way."""
    worker.signal(signal.SIGHUP)
    for _ in range(100):
        if worker.line("After a SIGHUP, there should be a line that begins with interval.") == f"interval {interval}":
            return
    fail(f"After a SIGHUP, the line interval {interval} does not come.")


def test_the_numbers_go_on_after_a_reload(config):
    config.write_text("20\n")
    with Printer(config) as worker:
        begins(worker, 20)
        says(worker, "status 1", "After an interval")
        says(worker, "status 2", "After an interval")
        config.write_text("30\n")
        worker.signal(signal.SIGHUP)
        lines = [worker.line() for _ in range(6)]
        numbers = [line for line in lines if line.startswith("status")]
        if lines.count("interval 30") != 1 or numbers != [f"status {i}" for i in range(3, 8)]:
            fail(f"After status 2 and a reload the worker prints {', '.join(lines)}.")


def test_a_reload_without_a_change_begins_a_new_interval(config):
    config.write_text(f"{LONG}\n")
    with Printer(config) as worker:
        begins(worker, LONG)
        for _ in range(3):
            worker.asleep()
            reload(worker, config, f"{LONG}\n", LONG, "After a SIGHUP")
        worker.silent(0.1, "A reload is no reason for a status")
        stop(worker)


@pytest.mark.parametrize("text", ["", "fast\n", "0\n", "-5\n", "12x\n", "1000001\n", "99999999999999999999\n", None], ids=["empty", "word", "zero", "negative", "letter_behind_it", "too_large", "far_too_large", "no_file"])
def test_a_bad_file_leaves_the_old_interval(config, text):
    config.write_text(f"{LONG}\n")
    with Printer(config) as worker:
        begins(worker, LONG)
        worker.asleep()
        config.write_text(text) if text is not None else config.unlink()
        worker.signal(signal.SIGHUP)
        says(worker, f"interval {LONG}", "After a reload of a file without a good number")
        worker.silent(0.03, "The old interval of ten minutes should stay, but there is a line")
        stop(worker)


def test_the_work_goes_on_after_a_bad_file(config):
    config.write_text("20\n")
    with Printer(config) as worker:
        begins(worker, 20)
        config.unlink()
        reload_until(worker, 20)
        lines = [worker.line() for _ in range(2)]
        if not all(line.startswith("status") for line in lines):
            fail(f"After a reload without a file the worker should go on with status lines, but it prints {', '.join(lines)}.")


def test_a_bad_file_at_the_start(config):
    for text in ("", "0\n", "x\n", None):
        config.write_text(text) if text is not None else config.unlink()
        r = run(config)
        assert (r.returncode, r.stdout, r.stderr != b"") == (1, b"", True)


# Each function in which a program can wait sends a signal to itself, in the first call, right before it begins to wait.
SIGNAL_BEFORE_WAIT = r"""
#include <poll.h>
#include <signal.h>
#include <sys/epoll.h>
#include <sys/select.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>
static void now(void) { static int calls; if (calls++ == 0) kill(getpid(), SIGNAL); }
int nanosleep(const struct timespec *a, struct timespec *b) { REAL(nanosleep); now(); return real(a, b); }
int clock_nanosleep(clockid_t c, int f, const struct timespec *a, struct timespec *b) { REAL(clock_nanosleep); now(); return real(c, f, a, b); }
int usleep(useconds_t t) { REAL(usleep); now(); return real(t); }
unsigned sleep(unsigned t) { REAL(sleep); now(); return real(t); }
int pause(void) { REAL(pause); now(); return real(); }
int poll(struct pollfd *p, nfds_t n, int t) { REAL(poll); now(); return real(p, n, t); }
int ppoll(struct pollfd *p, nfds_t n, const struct timespec *t, const sigset_t *m) { REAL(ppoll); now(); return real(p, n, t, m); }
int select(int n, fd_set *r, fd_set *w, fd_set *e, struct timeval *t) { REAL(select); now(); return real(n, r, w, e, t); }
int pselect(int n, fd_set *r, fd_set *w, fd_set *e, const struct timespec *t, const sigset_t *m) { REAL(pselect); now(); return real(n, r, w, e, t, m); }
int epoll_wait(int q, struct epoll_event *e, int n, int t) { REAL(epoll_wait); now(); return real(q, e, n, t); }
int epoll_pwait(int q, struct epoll_event *e, int n, int t, const sigset_t *m) { REAL(epoll_pwait); now(); return real(q, e, n, t, m); }
int sigsuspend(const sigset_t *m) { REAL(sigsuspend); now(); return real(m); }
int sigwait(const sigset_t *m, int *s) { REAL(sigwait); now(); return real(m, s); }
int sigwaitinfo(const sigset_t *m, siginfo_t *i) { REAL(sigwaitinfo); now(); return real(m, i); }
int sigtimedwait(const sigset_t *m, siginfo_t *i, const struct timespec *t) { REAL(sigtimedwait); now(); return real(m, i, t); }
ssize_t read(int fd, void *b, size_t n) { REAL(read); struct stat s; if (fstat(fd, &s) == 0 && !S_ISREG(s.st_mode)) now(); return real(fd, b, n); }
"""


def test_a_sighup_right_before_the_worker_waits(config):
    config.write_text(f"{LONG}\n")
    with Printer(config, env=preload("hup", "#define SIGNAL SIGHUP\n" + SIGNAL_BEFORE_WAIT)) as worker:
        begins(worker, LONG)
        says(worker, f"interval {LONG}", "When a SIGHUP comes right before the worker begins to wait")


def test_a_sigterm_right_before_the_worker_waits(config):
    config.write_text(f"{LONG}\n")
    with Printer(config, env=preload("term", "#define SIGNAL SIGTERM\n" + SIGNAL_BEFORE_WAIT)) as worker:
        begins(worker, LONG)
        says(worker, "stopped", "When a SIGTERM comes right before the worker begins to wait")
        worker.ends(0)


def test_many_signals_at_once(config):
    config.write_text(f"{LONG}\n")
    with Printer(config) as worker:
        begins(worker, LONG)
        for i in range(1, 501):
            config.write_text(f"{LONG + i % 7}\n")
            worker.signal(signal.SIGHUP)
        config.write_text("321\n")
        worker.signal(signal.SIGHUP)
        for _ in range(502):
            line = worker.line("After many reloads, the last line should be interval 321.")
            if line == "interval 321":
                break
            if not line.startswith("interval 60000"):
                fail(f"Between the reloads there is this line: {line}")
        worker.signal(signal.SIGTERM)
        while (line := worker.line("After a SIGTERM, the last line should be stopped.")) == "interval 321":
            pass  # the last two signals came one by one
        if line != "stopped":
            fail(f"After a SIGTERM there is this line: {line}")
        worker.ends(0)
