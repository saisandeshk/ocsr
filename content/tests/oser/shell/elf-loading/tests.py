import json
import os
import subprocess

import pytest

PROGRAM = json.loads(os.environ["PROGRAM"])

TARGET = r"""
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
int filled = 1;
int main(void)
{
    int local = 0;
    printf("code %p filled %p local %p small %p large %p\n", (void *)main, (void *)&filled, (void *)&local, malloc(10), malloc(100 << 20));
    fflush(stdout);
    pause();
}
"""


def mapview(*args):
    return subprocess.run([*PROGRAM, *map(str, args)], capture_output=True, text=True, timeout=10)


def maps(pid):
    """The mappings of a process: start, end, permissions, offset, path."""
    rows = []
    with open(f"/proc/{pid}/maps") as f:
        for line in f:
            span, permissions, offset, _, _, *path = line.rstrip("\n").split(maxsplit=5)
            start, end = (int(x, 16) for x in span.split("-"))
            rows.append((start, end, permissions, offset, path[0] if path else ""))
    return rows


def programs(pid):
    """What mapview should print about a process."""
    return "".join(f"{s:08x}-{e:08x} {p} {o} {path}\n" for s, e, p, o, path in maps(pid) if "x" in p and path.startswith("/"))


@pytest.fixture(scope="module")
def make(tmp_path_factory):
    """Starts a program made from the target, at a path of our choice. Returns its PID and its addresses."""
    root, running = tmp_path_factory.mktemp("target"), []
    (root / "target.c").write_text(TARGET)

    def start(name):
        at = root / name
        at.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["gcc", "-o", at, root / "target.c"], check=True)
        p = subprocess.Popen([at], stdout=subprocess.PIPE, text=True)
        running.append(p)
        words = p.stdout.readline().split()
        return p.pid, dict(zip(words[::2], words[1::2])), str(at)

    yield start
    for p in running:
        p.kill()
        p.wait()


@pytest.fixture(scope="module")
def target(make):
    return make("target")


def test_the_executable_mappings_of_a_program_and_its_libraries(target):
    pid, _, path = target
    r = mapview(pid)
    assert r.stdout == programs(pid)
    assert path in r.stdout and "libc" in r.stdout
    assert r.returncode == 0


def test_code_and_a_global_variable_belong_to_the_file(target):
    pid, at, path = target
    assert mapview(pid, at["code"], at["filled"]).stdout == f"{at['code']} r-xp {path}\n{at['filled']} rw-p {path}\n"


def test_a_local_variable_lies_on_the_stack(target):
    pid, at, _ = target
    assert mapview(pid, at["local"]).stdout == f"{at['local']} rw-p [stack]\n"


def test_a_small_block_lies_on_the_heap_and_a_large_one_elsewhere(target):
    pid, at, _ = target
    assert mapview(pid, at["small"], at["large"]).stdout == f"{at['small']} rw-p [heap]\n{at['large']} rw-p anonymous\n"


def test_an_address_that_nothing_is_mapped_to(target):
    assert mapview(target[0], "0x10").stdout == "0x10 not mapped\n"


def test_the_end_of_a_range_is_not_part_of_it(target):
    pid, _, _ = target
    starts = {row[0] for row in maps(pid)}
    first, end, permissions, _, path = next(row for row in maps(pid) if row[4] and row[1] not in starts)
    assert mapview(pid, hex(first)).stdout == f"{first:#x} {permissions} {path}\n"
    assert mapview(pid, hex(end - 1)).stdout == f"{end - 1:#x} {permissions} {path}\n"
    assert mapview(pid, hex(end)).stdout == f"{end:#x} not mapped\n"


def test_a_path_with_blanks(make):
    pid, at, path = make("my own program")
    assert mapview(pid).stdout == programs(pid)
    assert mapview(pid, at["code"]).stdout == f"{at['code']} r-xp {path}\n"


def test_a_long_path(make):
    pid, at, path = make("/".join(["a" * 200] * 4) + "/target")
    assert mapview(pid).stdout == programs(pid)
    assert mapview(pid, at["code"]).stdout == f"{at['code']} r-xp {path}\n"


def test_a_process_that_does_not_exist():
    r = mapview(2**22 + 1)
    assert r.stdout == ""
    assert r.stderr != ""
    assert r.returncode == 1
