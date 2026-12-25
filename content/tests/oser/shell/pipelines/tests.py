import json
import os
import re
import subprocess

import pytest

PROGRAM = json.loads(os.environ["PROGRAM"])


@pytest.fixture
def msh(tmp_path):
    """Runs your shell on these lines, in a folder with a few files and programs."""

    def run(*lines, options=()):
        text = "".join(line + "\n" for line in lines)
        try:
            return subprocess.run([*PROGRAM, *options], input=text, capture_output=True, text=True, timeout=3, cwd=tmp_path)
        except subprocess.TimeoutExpired:
            pytest.fail("The shell did not come to the end of these lines.", pytrace=False)

    def program(name, *lines):
        (tmp_path / name).write_text("#!/bin/sh\n" + "\n".join(lines) + "\n")
        (tmp_path / name).chmod(0o755)

    (tmp_path / "fruit.txt").write_text("plum\nfig\npear\napple\n")
    (tmp_path / "three").mkdir()
    for name in "abc":
        (tmp_path / "three" / name).touch()
    program("late", "sleep 0.1", "echo late")
    program("pid", "echo $$")
    program("open", "cat $1", "for n in 0 1 2 3 4 5 6 7 8 9; do if { true >&$n; } 2>/dev/null; then echo $n; fi; done")
    program("shell-descriptors", "ls /proc/$PPID/fd | wc -l")
    program("shell-children", "cat /proc/$PPID/task/$PPID/children | wc -w")
    return run


def test_a_program_with_its_arguments(msh):
    r = msh("echo hello   world")
    assert r.stdout == "hello world\n"
    assert r.returncode == 0


def test_one_line_after_the_other(msh):
    assert msh("./late", "echo second").stdout == "late\nsecond\n"


def test_three_files_are_counted(msh):
    assert msh("cd three", "ls | wc -l").stdout == "3\n"


def test_programs_see_what_the_built_ins_changed(msh, tmp_path):
    r = msh("set COLOR blue", "printenv COLOR", "cd three", "pwd", "ls", "get COLOR")
    assert r.stdout == f"blue\n{tmp_path.resolve()}/three\na\nb\nc\nblue\n"


def test_input_and_output_from_files(msh, tmp_path):
    r = msh("sort < fruit.txt > sorted.txt", "cat sorted.txt")
    assert r.stdout == "apple\nfig\npear\nplum\n"


def test_a_pipeline_with_a_file_at_each_end(msh, tmp_path):
    r = msh("sort<fruit.txt|head -n 2|tr a-z A-Z>first.txt")
    assert r.stdout == ""
    assert (tmp_path / "first.txt").read_text() == "APPLE\nFIG\n"


def test_twenty_commands_in_a_row(msh):
    assert msh("echo through" + " | cat" * 19).stdout == "through\n"


def test_after_a_built_in_wrote_to_a_file_output_is_as_before(msh, tmp_path):
    r = msh("pwd > here.txt", "pwd", "echo next")
    assert (tmp_path / "here.txt").read_text() == f"{tmp_path.resolve()}\n"
    assert r.stdout == f"{tmp_path.resolve()}\nnext\n"


@pytest.mark.parametrize("line", ["touch ran < missing.txt", "touch ran > missing/out.txt", "pwd > missing/out.txt"])
def test_a_file_that_cannot_be_opened(msh, tmp_path, line):
    r = msh(line, "echo next", "pwd")
    assert r.stdout == f"next\n{tmp_path.resolve()}\n"
    assert "missing" in r.stderr
    assert not (tmp_path / "ran").exists(), "the command must not run"


def test_a_program_that_does_not_exist(msh):
    r = msh("no-such-program", "no-such-program | wc -c", "echo next")
    assert r.stdout == "0\nnext\n"
    assert "no-such-program" in r.stderr
    assert r.returncode == 0


@pytest.mark.parametrize("line", ["touch ran |", "touch ran | | cat", "touch ran | cat <", "| touch ran"])
def test_a_line_that_is_not_valid_starts_nothing(msh, tmp_path, line):
    r = msh(line, "echo next")
    assert r.stdout == "next\n"
    assert r.stderr != ""
    assert not (tmp_path / "ran").exists()


def test_more_than_a_pipe_can_hold(msh):
    assert msh("head -c 5000000 /dev/zero | cat | wc -c", "echo next").stdout == "5000000\nnext\n"


def test_a_reader_that_stops_early(msh):
    assert msh("yes | cat | head -n 1", "echo next").stdout == "y\nnext\n"


def test_no_command_sees_a_pipe_end_that_is_not_its_own(msh):
    assert msh("echo first | ./open - | ./open -").stdout == "first\n0\n1\n2\n0\n1\n2\n"


def test_the_shell_does_not_collect_descriptors(msh):
    lines = ["echo a | cat | cat > /dev/null", "pwd > /dev/null", "cat < missing.txt"] * 20
    before, after = msh("./shell-descriptors", *lines, "./shell-descriptors").stdout.split()
    assert after == before


def test_the_shell_leaves_no_child_behind(msh):
    assert msh("./late | true", "true | true | true", "./shell-children").stdout == "1\n", "the one child should be the program that counts"


def test_the_trace_names_every_program_and_its_PID(msh):
    r = msh("./pid | cat", options=["-t"])
    pid = r.stdout.strip()
    assert pid.isdigit(), "the trace must not mix with the output"
    assert re.search(rf"\b{pid}\b.*pid|pid.*\b{pid}\b", r.stderr)
    assert re.search(r"\d.*\bcat\b|\bcat\b.*\d", r.stderr)


def test_the_trace_does_not_change_the_count(msh):
    assert msh("cd three", "ls | wc -l", options=["-t"]).stdout == "3\n"


def test_nothing_runs_after_exit(msh):
    r = msh("echo first", "exit", "echo second")
    assert r.stdout == "first\n"
    assert r.returncode == 0
