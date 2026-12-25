import json
import os
import pty
import re
import select
import signal
import time

import pytest

PROGRAM = json.loads(os.environ["PROGRAM"])
CTRL_C, CTRL_Z = "\x03", "\x1a"


def stat(pid):
    """State, group and session of a process, or None when it is gone."""
    try:
        with open(f"/proc/{pid}/stat") as f:
            state, _, group, session = f.read().rpartition(")")[2].split()[:4]
        return state, int(group), int(session)
    except (FileNotFoundError, ProcessLookupError):
        return None


def state(pid):
    s = stat(pid)
    return s and s[0]


def goes_on(pid):
    """Neither stopped nor ended. Whether it sleeps or computes at this very moment does not matter."""
    return state(pid) in ("S", "R", "D")


patience = 3  # seconds. After one wait in vain the others are shorter: it is often the same mistake.


def give_up():
    global patience
    patience = 0.5


def soon(what):
    """Whether something becomes true within a moment."""
    end = time.monotonic() + patience
    while not what():
        if time.monotonic() > end:
            give_up()
            return False
        time.sleep(0.005)
    return True


class Terminal:
    """A terminal with your program on it."""

    def __init__(self, folder):
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            os.chdir(folder)
            os.execv(PROGRAM[0], PROGRAM)
        self.text = ""
        self.prompt()

    def wait(self, pattern):
        """Reads until the pattern has appeared."""
        end = time.monotonic() + patience
        while not (found := re.search(pattern, self.text)):
            left = end - time.monotonic()
            ready = left > 0 and select.select([self.fd], [], [], left)[0]
            if not ready:
                give_up()
                raise AssertionError(f"{pattern!r} did not appear. The terminal shows {self.text!r}")
            try:
                self.text += os.read(self.fd, 4096).decode()
            except OSError:
                raise AssertionError(f"your program has ended. The terminal shows {self.text!r}") from None
        before, self.text = self.text[: found.start()], self.text[found.end() :]
        return found, before

    def prompt(self):
        """Waits for the prompt. Returns what stood before it."""
        return self.wait(r"\$ ")[1]

    def type(self, keys):
        os.write(self.fd, keys.encode())

    def do(self, line):
        self.type(line + "\n")
        return self.prompt()

    def start(self):
        """Starts a job that lasts, and returns its PID."""
        self.type("./job\n")
        pid = int(self.wait(r"job (\d+)\r?\n")[0][1])
        assert soon(lambda: self.in_front() == stat(pid)[1]), "the group of the job has the terminal"
        return pid

    def in_front(self):
        """The process group that has the terminal."""
        return os.tcgetpgrp(self.fd)

    def is_ready(self):
        """Your program has the terminal, as it should whenever there is a prompt."""
        assert self.in_front() == stat(self.pid)[1], "the terminal belongs to another process group"

    def end(self):
        for p in filter(str.isdigit, os.listdir("/proc")):
            s = stat(p)
            if s and s[2] == self.pid:
                os.kill(int(p), signal.SIGKILL)
        os.close(self.fd)
        os.waitpid(self.pid, 0)


def script(folder, name, *lines):
    (folder / name).write_text("#!/bin/sh\n" + "\n".join(lines) + "\n")
    (folder / name).chmod(0o755)


@pytest.fixture
def terminal(tmp_path):
    script(tmp_path, "job", "echo job $$", "exec sleep 30")
    script(tmp_path, "ignored", "grep SigIgn /proc/self/status")
    t = Terminal(tmp_path)
    yield t
    t.end()


def test_a_program_runs_and_the_prompt_comes_back(terminal):
    assert "one two" in terminal.do("echo one     two")
    terminal.is_ready()


def test_a_job_has_a_process_group_of_its_own(terminal):
    pid = terminal.start()
    assert stat(pid)[1] == pid
    assert stat(terminal.pid)[1] != pid


def test_ctrl_c_ends_the_job_and_the_prompt_survives(terminal):
    pid = terminal.start()
    terminal.type(CTRL_C)
    terminal.prompt()
    assert state(pid) is None
    terminal.is_ready()
    assert "still here" in terminal.do("echo still     here")


def test_ctrl_z_stops_the_job_and_your_program_has_the_terminal(terminal):
    pid = terminal.start()
    terminal.type(CTRL_Z)
    terminal.prompt()
    assert state(pid) == "T"
    terminal.is_ready()
    assert "still here" in terminal.do("echo still     here")


def test_bg_lets_it_go_on_behind_the_prompt(terminal):
    pid = terminal.start()
    terminal.type(CTRL_Z)
    terminal.prompt()
    terminal.do("bg")
    assert soon(lambda: goes_on(pid))
    terminal.is_ready()


def test_ctrl_c_at_the_prompt_ends_nothing(terminal):
    pid = terminal.start()
    terminal.type(CTRL_Z)
    terminal.prompt()
    terminal.do("bg")
    terminal.type(CTRL_C)
    assert "still here" in terminal.do("echo still     here")
    assert goes_on(pid)


def test_fg_brings_it_back_from_the_background(terminal):
    pid = terminal.start()
    terminal.type(CTRL_Z)
    terminal.prompt()
    terminal.do("bg")
    terminal.type("fg\n")
    assert soon(lambda: terminal.in_front() == pid)
    terminal.type(CTRL_C)
    terminal.prompt()
    assert state(pid) is None
    terminal.is_ready()


def test_fg_goes_on_with_a_stopped_job(terminal):
    pid = terminal.start()
    for _ in range(3):
        terminal.type(CTRL_Z)
        terminal.prompt()
        assert state(pid) == "T"
        terminal.type("fg\n")
        assert soon(lambda: terminal.in_front() == pid and goes_on(pid))
    terminal.type(CTRL_C)
    terminal.prompt()
    assert state(pid) is None


def test_bg_and_fg_without_a_job(terminal):
    terminal.do("bg")
    terminal.do("fg")
    assert "still here" in terminal.do("echo still     here")


def test_a_program_that_does_not_exist(terminal):
    terminal.do("./no-such-program")
    terminal.is_ready()
    assert "still here" in terminal.do("echo still     here")


def test_a_program_ignores_no_signal_that_yours_ignores(terminal):
    mask = int(re.search(r"SigIgn:\s*([0-9a-f]+)", terminal.do("./ignored"))[1], 16)
    names = ["SIGINT", "SIGQUIT", "SIGTSTP", "SIGTTIN", "SIGTTOU", "SIGCHLD"]
    assert [n for n in names if mask >> (getattr(signal, n) - 1) & 1] == []


def test_a_job_that_ended_in_the_background_is_collected(terminal):
    pid = terminal.start()
    terminal.type(CTRL_Z)
    terminal.prompt()
    terminal.do("bg")
    os.kill(pid, signal.SIGKILL)
    assert soon(lambda: state(pid) in ("Z", None))
    terminal.do("")
    assert state(pid) is None
    terminal.do("fg")
    terminal.is_ready()


def test_exit_ends_your_program(terminal):
    terminal.type("exit\n")
    assert soon(lambda: state(terminal.pid) == "Z")
