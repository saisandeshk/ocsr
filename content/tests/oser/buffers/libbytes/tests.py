import os
import subprocess
import time
from pathlib import Path

import pytest

FOLDER = Path(os.environ["SOURCE"]).parent


def gcc(*args, folder):
    return subprocess.run(["gcc", "-std=gnu17", "-I", FOLDER, *map(str, args)], cwd=folder, capture_output=True, text=True)


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """pick and grep, each linked with libbytes.a."""
    to = tmp_path_factory.mktemp("built")
    for name in ("libbytes", "pick", "grep"):
        r = gcc("-c", FOLDER / f"{name}.c", folder=to)
        assert r.returncode == 0, r.stderr
    subprocess.run(["ar", "rcs", "libbytes.a", "libbytes.o"], cwd=to, check=True)
    for name in ("pick", "grep"):
        r = gcc("-o", name, f"{name}.o", "libbytes.a", folder=to)
        assert r.returncode == 0, r.stderr
    return to


def run(program, *args, text=""):
    return subprocess.run([program, *args], input=text, capture_output=True, text=True, timeout=10)


@pytest.mark.parametrize("name", ["array", "reader"])
def test_a_program_cannot_see_into_the_struct(name, tmp_path):
    (tmp_path / "holds.c").write_text(f'#include "libbytes.h"\nstruct {name} *pointer;\n')
    (tmp_path / "looks.c").write_text(f'#include "libbytes.h"\nsize_t size = sizeof(struct {name});\n')
    holds = gcc("-c", "holds.c", folder=tmp_path)
    assert holds.returncode == 0, holds.stderr
    assert gcc("-c", "looks.c", folder=tmp_path).returncode != 0


def test_pick_prints_the_second_field(built):
    r = run(built / "pick", "2", text="red,10\nblue,20\n")
    assert r.stdout == "10\n20\n"
    assert r.returncode == 0


def test_pick_prints_the_first_and_the_last_field(built):
    assert run(built / "pick", "1", text="red,10\nblue,20\n").stdout == "red\nblue\n"
    assert run(built / "pick", "3", text="a,b,c\nd,e,\n").stdout == "c\n\n"


def test_pick_gives_an_empty_line_for_a_field_that_is_not_there(built):
    assert run(built / "pick", "3", text="a,b,c\none\n\nd,e,f").stdout == "c\n\n\nf\n"


def test_a_long_row_after_a_short_one(built):
    long = ",".join(f"field{i}" for i in range(2000))
    assert run(built / "pick", "2", text=f"a,b\n{long}\nc,d\n").stdout == "b\nfield1\nd\n"
    assert run(built / "pick", "2000", text=f"a,b\n{long}\n").stdout == "\nfield1999\n"


def test_a_row_that_arrives_in_two_parts(built):
    p = subprocess.Popen([built / "pick", "2"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    p.stdin.write("a,b\n" + "x" * 300 + ",mid")
    p.stdin.flush()
    time.sleep(0.05)
    out, _ = p.communicate("dle,z\n", timeout=10)
    assert out == "b\nmiddle\n"


@pytest.mark.parametrize("number", ["0", "-1", "two"])
def test_pick_refuses_a_field_number_like(built, number):
    r = run(built / "pick", number, text="a,b\n")
    assert r.returncode == 1
    assert r.stdout == ""


def test_grep_prints_the_lines_with_the_text(built):
    text = "a red pear\nblue\n" + "x" * 5000 + "red\nRed\n"
    assert run(built / "grep", "red", text=text).stdout == "a red pear\n" + "x" * 5000 + "red\n"
    assert run(built / "grep", "a.b", text="axb\na.b\n").stdout == "a.b\n"
