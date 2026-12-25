import json
import os
import subprocess

import pytest

PROGRAM = json.loads(os.environ["PROGRAM"])


def shell(*lines, **more):
    return subprocess.run(PROGRAM, input="".join(line + "\n" for line in lines), capture_output=True, text=True, timeout=10, **more)


def test_it_starts_in_the_directory_and_environment_it_was_given(tmp_path):
    r = shell("pwd", "get COLOR", cwd=tmp_path, env={"COLOR": "green"})
    assert r.stdout == f"{tmp_path.resolve()}\ngreen\n"


def test_a_path_with_many_steps(tmp_path):
    (tmp_path / "a/b/c").mkdir(parents=True)
    r = shell("cd a/b/c", "pwd", "cd ../..", "pwd", cwd=tmp_path)
    assert r.stdout == f"{tmp_path.resolve()}/a/b/c\n{tmp_path.resolve()}/a\n"


@pytest.mark.parametrize("line", ["cd /no/such/directory", "get NO_SUCH_NAME", "dance", "set COLOR"])
def test_a_failure_is_told_on_standard_error(line):
    quiet, loud = shell("set A b", "exit"), shell(line, "exit")
    assert len(loud.stderr) > len(quiet.stderr), "something besides the prompt"
    assert loud.stdout == ""
    assert loud.returncode == 0
