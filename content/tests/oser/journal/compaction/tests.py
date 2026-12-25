import os
from pathlib import Path

import pytest
from disk import CAN_WATCH, STOPPED, power_cut, watched
from serving import fail, run

OLD = "a=old\nb=" + "x" * 200 + "\n"
HISTORY = "x=1\ny=2\nx=3\ndelete y\nz=" + "new" * 100 + "\n"
NEW = "x=3\nz=" + "new" * 100 + "\n"


@pytest.fixture
def path(tmp_path):
    return tmp_path / "snapshot"


def compact(path, history):
    r = run(path, input=history.encode())
    if r.returncode:
        fail(f"compaction ended with status {r.returncode}: {r.stderr.decode(errors='replace')}")
    return path.read_text()


def leaves(path, history, *lines):
    got = sorted(compact(path, history).splitlines())
    assert got == sorted(lines)


def test_the_example_of_the_exercise(path):
    leaves(path, "x=1\ny=2\nx=3\ndelete y\n", "x=3")


def test_a_key_that_comes_back_after_its_deletion(path):
    leaves(path, "x=1\ndelete x\nx=2\ny=1\ndelete y\n", "x=2")


def test_a_key_that_was_never_there_can_be_deleted(path):
    leaves(path, "delete x\ny=1\ndelete z\n", "y=1")


def test_the_value_is_everything_behind_the_first_equals_sign(path):
    leaves(path, "a=b=c\nb=\nc= two words \nd==\n", "a=b=c", "b=", "c= two words ", "d==")


def test_of_nothing_an_empty_snapshot_is_left(path):
    assert compact(path, "") == ""
    assert compact(path, "x=1\ndelete x\n") == ""


def test_the_new_snapshot_takes_the_place_of_the_old_one(path):
    path.write_text(OLD)
    leaves(path, "x=1\n", "x=1")
    leaves(path, "y=2\n", "y=2")


def test_a_long_history(path):
    history = "".join(f"key{i % 700}={i}\n" + (f"delete key{i * 31 % 700}\n" if i % 3 == 0 else "") for i in range(20000))
    want = {}
    for line in history.splitlines():
        if line.startswith("delete "):
            want.pop(line[7:], None)
        else:
            key, _, value = line.partition("=")
            want[key] = value
    leaves(path, history, *(f"{k}={v}" for k, v in want.items()))


def test_nothing_else_is_left_in_the_directory(path):
    path.write_text(OLD)
    compact(path, HISTORY)
    assert os.listdir(path.parent) == ["snapshot"]


def test_who_reads_the_old_snapshot_is_not_disturbed(path):
    path.write_text(OLD)
    with path.open() as reader:
        assert reader.read(5) == OLD[:5]
        compact(path, HISTORY)
        if reader.read() != OLD[5:]:
            fail("The old snapshot was open, and its content changed under the reader.")


def test_a_snapshot_in_another_directory(tmp_path):
    (tmp_path / "data").mkdir()
    (tmp_path / "here").mkdir()
    r = run("../data/snapshot", input=b"x=1\n", cwd=tmp_path / "here")
    assert r.returncode == 0
    assert (tmp_path / "data/snapshot").read_text() == "x=1\n"
    assert os.listdir(tmp_path / "here") == []


def test_a_directory_that_does_not_exist(tmp_path):
    assert run(tmp_path / "nowhere/snapshot", input=b"x=1\n").returncode == 1


if CAN_WATCH:

    def whole(path, old, what):
        """The snapshot is the old one or the new one."""
        got = path.read_text() if path.exists() else None
        if got != old and (got is None or sorted(got.splitlines()) != sorted(NEW.splitlines())):
            state = "is gone" if got is None else f"has {len(got)} bytes"
            fail(f"{what}. After that the snapshot {state}. It should be the old one with {len(old or '')} bytes or the new one with {len(NEW)}.")

    @pytest.mark.parametrize("old", [OLD, None], ids=["old_snapshot", "first_snapshot"])
    def test_it_can_be_killed_at_any_change_with(path, old):
        for stop in range(1, 100):
            for f in path.parent.iterdir():
                f.unlink()
            if old is not None:
                path.write_text(old)
            r, changes = watched(path, stop=stop, input=HISTORY.encode())
            if r.returncode != STOPPED:
                break
            whole(path, old, f"The program was killed at its change number {stop}: {changes[-1]}")
        assert r.returncode == 0

    def test_what_a_killed_run_left_does_not_disturb_the_next(path):
        for stop in range(1, 6):
            path.write_text(OLD)
            r, _ = watched(path, stop=stop, input=HISTORY.encode())
            if r.returncode != STOPPED:
                if stop == 1:
                    fail("The program has changed nothing on the disk.")
                break
            leaves(path, "k=1\n", "k=1")

    @pytest.mark.parametrize("mode, what", [("write", "Writing"), ("sync", "fsync"), ("rename", "rename")], ids=["write", "fsync", "rename"])
    def test_the_old_snapshot_stays_after_a_failed(path, mode, what):
        path.write_text(OLD)
        r, changes = watched(path, mode=mode, input=HISTORY.encode())
        if not any(c.what == mode for c in changes):
            fail(f"The program has never called {what.lower()}.")
        if r.returncode != 1:
            fail(f"{what} failed, but the program ended with status {r.returncode} instead of 1.")
        if not path.exists() or path.read_text() != OLD:
            fail(f"{what} failed, and the old snapshot is not there any more.")
        others = sorted(set(os.listdir(path.parent)) - {"snapshot"})
        if others:
            fail(f"{what} failed, and this was left in the directory: {', '.join(others)}.")

    def test_a_write_may_take_only_some_of_the_bytes(path):
        r, _ = watched(path, mode="short", input=HISTORY.encode())
        assert r.returncode == 0
        assert sorted(path.read_text().splitlines()) == sorted(NEW.splitlines())

    def test_the_new_snapshot_survives_a_power_cut(path):
        path.write_text(OLD)
        r, changes = watched(path, input=HISTORY.encode())
        assert r.returncode == 0
        if why := power_cut(changes):
            fail(why)

    def test_the_new_file_is_made_in_the_directory_of_the_snapshot(tmp_path):
        (tmp_path / "data").mkdir()
        r, changes = watched("data/snapshot", input=HISTORY.encode(), cwd=tmp_path)
        assert r.returncode == 0
        for c in changes:
            if c.what == "rename" and c.path.parent != Path(c.to).parent:
                fail(f"{c.path} cannot become {c.to} when the two directories are on different file systems.")
