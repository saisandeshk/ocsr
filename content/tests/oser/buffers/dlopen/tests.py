import json
import os
import re
import subprocess

import pytest

PROGRAM = json.loads(os.environ["PROGRAM"])
SOURCE = os.environ["SOURCE"]


def dlopen(*args):
    return subprocess.run([*PROGRAM, *map(str, args)], capture_output=True, text=True, timeout=10)


def library(folder, name, code):
    """A shared library made from this C code."""
    source, made = folder / f"{name}.c", folder / f"{name}.so"
    source.write_text("#include <stddef.h>\n" + code)
    subprocess.run(["gcc", "-shared", "-fPIC", "-o", made, source], check=True)
    return made


@pytest.fixture(scope="module")
def own(tmp_path_factory):
    """The library in your file."""
    made = tmp_path_factory.mktemp("own") / "libfields.so"
    built = subprocess.run(["gcc", "-shared", "-fPIC", "-o", made, SOURCE], capture_output=True, text=True)
    assert built.returncode == 0, built.stderr
    return made


def test_your_library_splits_a_line(own):
    assert dlopen(own, "field_lengths", "red,,blue,").stdout == "3 0 4 0\n"


def test_an_empty_line_has_one_empty_field(own):
    assert dlopen(own, "field_lengths", "").stdout == "0\n"


def test_a_line_with_a_thousand_fields(own):
    assert dlopen(own, "field_lengths", "x," * 999).stdout == "1 " * 999 + "0\n"


def test_the_function_that_runs_is_the_one_in_the_library(tmp_path):
    seven = library(tmp_path, "seven", "size_t field_lengths(const char *l, size_t n, size_t *to, size_t room) { (void)l; (void)n; if (room > 0) to[0] = 7; if (room > 1) to[1] = 77; return 2; }")
    assert dlopen(seven, "field_lengths", "a,b,c").stdout == "7 77\n"


def test_the_function_can_have_any_name(tmp_path):
    two = library(tmp_path, "two", "size_t first(const char *l, size_t n, size_t *to, size_t room) { (void)l; if (room) *to = n; return 1; } size_t second(const char *l, size_t n, size_t *to, size_t room) { (void)l; if (room) *to = 10 * n; return 1; }")
    assert dlopen(two, "first", "abc").stdout == "3\n"
    assert dlopen(two, "second", "abc").stdout == "30\n"


def test_a_library_that_is_not_there(tmp_path):
    r = dlopen(tmp_path / "nowhere.so", "field_lengths", "a,b")
    assert r.returncode == 1
    assert r.stdout == ""
    assert r.stderr != ""


def test_a_file_that_is_no_library(tmp_path):
    (tmp_path / "notes.so").write_text("not a library\n")
    r = dlopen(tmp_path / "notes.so", "field_lengths", "a,b")
    assert r.returncode == 1
    assert r.stdout == ""
    assert r.stderr != ""


def test_a_function_that_is_not_in_the_library(own):
    r = dlopen(own, "no_such_function", "a,b")
    assert r.returncode == 1, "a negative status is the number of the signal that ended the program"
    assert r.stdout == ""
    assert r.stderr != ""


def test_only_the_splitter_is_exported(own):
    listed = subprocess.run(["nm", "-D", "--defined-only", own], capture_output=True, text=True, check=True).stdout
    names = {line.split()[-1] for line in listed.splitlines()}
    assert {n for n in names if not re.match(r"_|main$", n)} == {"field_lengths"}
