import json
import os
import subprocess
import sys

import pytest

PROGRAM = json.loads(os.environ["PROGRAM"])


def run(*command, **more):
    try:
        return subprocess.run([*PROGRAM, *command], capture_output=True, text=True, timeout=5, **more)
    except subprocess.TimeoutExpired:
        pytest.fail("It did not come to an end.", pytrace=False)


def test_a_program_that_cannot_be_started_is_named_on_standard_error():
    r = run("no-such-program", "hello")
    assert "no-such-program" in r.stderr
    assert r.stdout == ""
    assert r.returncode == 1


def test_a_program_is_found_wherever_PATH_leads(tmp_path):
    tool = tmp_path / "greet"
    tool.write_text("#!/bin/sh\necho good morning\n")
    tool.chmod(0o755)
    r = run("greet", env={"PATH": f"/nowhere:{tmp_path}:/usr/bin:/bin"})
    assert r.stdout == "good morning\nexit 0\n"


OPEN = """
import os
def is_open(n):
    try: os.fstat(n)
    except OSError: return False
    return True
print(*[n for n in range(256) if is_open(n)])
"""


def test_the_program_finds_three_descriptors_open_and_no_others():
    r = run(sys.executable, "-c", OPEN, stdin=subprocess.DEVNULL)
    assert r.stdout == "0 1 2\nexit 0\n"
