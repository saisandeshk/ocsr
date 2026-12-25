import os
import subprocess
import time

import pytest
from races import HAS_TSAN, SOURCE, race_free
from serving import Program, fail, run, until


def find(folder, *args, workers=None):
    """Runs pfind in this folder. Returns the matches in order, the total, and all of the process."""
    r = run(*(["-j", workers] if workers else []), *args, within=10, cwd=folder)
    lines = r.stdout.decode().splitlines()
    if not lines or not lines[-1].startswith("total "):
        fail(f"The last line is {lines[-1]!r}, not the total." if lines else "Nothing was printed, not even the total.")
    return sorted(lines[:-1]), int(lines[-1].split()[1]), r


@pytest.fixture
def trees(tmp_path):
    (tmp_path / "a.txt").write_text("oak\nelm\noak tree\n")
    (tmp_path / "c.txt").write_text("fir\nan oak")
    (tmp_path / "none.txt").write_text("elm\n\nfir\n")
    (tmp_path / "empty.txt").write_text("")
    return tmp_path


def test_the_matches_of_one_file(trees):
    assert find(trees, "oak", "a.txt")[:2] == (["a.txt:1", "a.txt:3"], 2)


def test_several_files(trees):
    matches, total, r = find(trees, "oak", "a.txt", "none.txt", "c.txt", "empty.txt")
    assert (matches, total) == (["a.txt:1", "a.txt:3", "c.txt:2"], 3)
    assert r.returncode == 0


def test_nothing_is_found(trees):
    matches, total, r = find(trees, "birch", "a.txt", "c.txt")
    assert (matches, total, r.returncode) == ([], 0, 0)


def test_a_file_that_cannot_be_opened_does_not_change_the_rest(trees):
    for workers in (1, 2, 4):
        matches, total, r = find(trees, "oak", "a.txt", "b.txt", "c.txt", workers=workers)
        assert (matches, total) == (["a.txt:1", "a.txt:3", "c.txt:2"], 3)
        assert b"b.txt" in r.stderr
        assert r.returncode == 1


def test_a_folder_is_an_error_too(trees):
    (trees / "folder").mkdir()
    matches, total, r = find(trees, "oak", "folder", "c.txt")
    assert (matches, total, r.returncode) == (["c.txt:2"], 1, 1)
    assert b"folder" in r.stderr


def test_a_file_that_is_named_twice_is_searched_twice(trees):
    assert find(trees, "oak", "c.txt", "c.txt", "c.txt")[:2] == (["c.txt:2"] * 3, 3)


def test_the_number_of_workers_does_not_change_the_result(tmp_path):
    names = [f"{i}.txt" for i in range(300)]
    for i, name in enumerate(names):
        (tmp_path / name).write_text("".join("oak\n" if (i + n) % 3 == 0 else "elm\n" for n in range(i % 40)))
    want = sorted(f"{i}.txt:{n + 1}" for i in range(300) for n in range(i % 40) if (i + n) % 3 == 0)
    for workers in (1, 2, 4, 16):
        matches, total, _ = find(tmp_path, "oak", *names, workers=workers)
        assert total == len(matches) == len(want)
        assert matches == want


def test_more_files_that_fail_than_workers(trees):
    matches, total, r = find(trees, "oak", *(f"missing{i}" for i in range(200)), "a.txt", workers=2)
    assert (matches, total, r.returncode) == (["a.txt:1", "a.txt:3"], 2, 1)
    assert r.stderr.count(b"missing") == 200


def test_many_matches_in_one_file(tmp_path):
    (tmp_path / "many").write_text("oak\n" * 50000)
    matches, total, _ = find(tmp_path, "oak", "many", workers=2)
    assert total == len(matches) == 50000
    assert len(set(matches)) == 50000


@pytest.fixture
def blocked(tmp_path):
    """Starts pfind with so many matches that it has to wait: nobody reads what it prints."""
    path = "x" * 200
    (tmp_path / path).write_text("oak\n" * 300000)

    def start(workers):
        return Program("-j", workers, "oak", *[path] * 8, cwd=tmp_path, stdout=subprocess.PIPE)

    return start


def threads(p):
    return len(os.listdir(f"/proc/{p.pid}/task"))


def test_that_many_workers_search_at_the_same_time(blocked):
    counts = []
    for workers in (1, 4):
        with blocked(workers) as p:
            until(lambda: threads(p) > workers, f"With -j {workers} there are only {threads(p)} threads.")
            time.sleep(0.1)
            counts.append(threads(p))
    assert counts[1] - counts[0] == 3, "threads more with -j 4 than with -j 1"


def test_the_memory_does_not_grow_while_nobody_reads(blocked):
    with blocked(4) as p:
        time.sleep(0.8)
        assert p.is_running()
        if p.memory() > 60:
            fail(f"With 2400000 matches that nobody reads yet, the program uses {p.memory():.0f} MB.")


if HAS_TSAN:

    def test_no_data_race(tmp_path):
        names = [f"{i}.txt" for i in range(30)]
        for name in names:
            (tmp_path / name).write_text("oak\nelm\n" * 20)
        r = race_free(tmp_path, f'#include "{SOURCE}"\n', args=("-j", "4", "oak", *names, "missing"))
        assert r.stdout.splitlines()[-1] == "total 600"
