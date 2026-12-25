import os
import shutil

import pytest
from disk import CAN_WATCH, STOPPED, power_cut, watched
from serving import fail, run


@pytest.fixture
def home(tmp_path):
    (tmp_path / "home").mkdir()
    return tmp_path / "home"


def short(value):
    return repr(value if len(value) < 30 else value[:12] + b"..." + value[-6:])[1:]


def words(*args):
    return "kv " + " ".join(a if len(a) < 20 else a[:8] + "..." for a in args)


def kv(home, *args, status=0, when=""):
    """Runs one command, which has to end with this status, and returns what it printed."""
    r = run(*args, cwd=home)
    if r.returncode != status:
        end = f"was stopped by signal {-r.returncode}" if r.returncode < 0 else f"ended with status {r.returncode} instead of {status}"
        fail(f"{when}{words(*args)} {end}. On standard error: {r.stderr.decode(errors='replace') or 'nothing'}")
    if r.stdout and (status or args[0] != "get"):
        fail(f"{when}{words(*args)} should print nothing on standard output, but it prints {short(r.stdout)}.")
    return r.stdout


def holds(home, when="", **pairs):
    """These keys have these values, and None means that the key is not there."""
    for key, value in pairs.items():
        got = kv(home, "get", key, status=int(value is None), when=when)
        if value is not None and got != value.encode() + b"\n":
            fail(f"{when}kv get {key} should print {short(value.encode() + bytes([10]))}, but it prints {short(got)}.")


def size(home):
    return sum(f.stat().st_size for f in home.rglob("*") if f.is_file())


def journal(home, *args):
    """Runs a command that adds a record. Returns the file that it went into, and the length of that before and after."""
    before = {f: f.stat().st_size for f in home.rglob("*") if f.is_file()}
    kv(home, *args)
    grown = [f for f in home.rglob("*") if f.is_file() and f.stat().st_size > before.get(f, 0)]
    if len(grown) != 1:
        fail(f"{words(*args)} should make one file longer, the journal, but it was {len(grown)} files.")
    return grown[0], before.get(grown[0], 0), grown[0].stat().st_size


def test_a_value_is_there_in_the_next_run(home):
    kv(home, "put", "color", "red")
    holds(home, color="red")


def test_a_key_that_was_never_put_is_not_there(home):
    holds(home, color=None)
    kv(home, "put", "color", "red")
    holds(home, colo=None, colors=None, red=None)


def test_the_last_put_wins(home):
    for value in ("red", "a longer value", "", "blue"):
        kv(home, "put", "color", value)
        holds(home, color=value)


def test_a_deleted_key_is_not_there(home):
    kv(home, "put", "color", "red")
    kv(home, "put", "shape", "round")
    kv(home, "delete", "color")
    holds(home, color=None, shape="round")


def test_a_deleted_key_can_come_back(home):
    kv(home, "put", "color", "red")
    kv(home, "delete", "color")
    kv(home, "put", "color", "blue")
    holds(home, color="blue")


def test_a_key_that_is_not_there_can_be_deleted(home):
    kv(home, "delete", "color")
    holds(home, color=None)


def test_the_example_of_the_exercise(home):
    kv(home, "put", "color", "red")
    kv(home, "put", "color", "blue")
    kv(home, "compact")
    holds(home, color="blue")


def test_compaction_keeps_what_is_there_and_nothing_else(home):
    for command in ("put a 1", "put b 2", "put c 3", "delete b", "put a 4", "delete d", "put e 5", "delete e", "put e 6"):
        kv(home, *command.split())
    kv(home, "compact")
    holds(home, a="4", b=None, c="3", d=None, e="6")


def test_a_store_goes_on_after_its_compaction(home):
    for command in ("put a 1", "put b 2", "compact", "put a 3", "delete b", "put c 4"):
        kv(home, *command.split())
    holds(home, a="3", b=None, c="4")
    kv(home, "compact")
    kv(home, "compact")
    holds(home, a="3", b=None, c="4")


def test_a_store_without_keys_can_be_compacted(home):
    kv(home, "compact")
    holds(home, a=None)
    kv(home, "put", "a", "1")
    kv(home, "delete", "a")
    kv(home, "compact")
    holds(home, a=None)


def test_old_values_take_no_room_after_a_compaction(home):
    for i in range(20):
        kv(home, "put", "color", f"{i:010000d}")
    kv(home, "put", "shape", "s" * 50000)
    kv(home, "delete", "shape")
    kv(home, "compact")
    if size(home) > 20000:
        fail(f"One value of 10000 bytes is left, but after the compaction the files have {size(home)} bytes.")
    holds(home, color=f"{19:010000d}", shape=None)


def test_keys_and_values_are_any_bytes(home):
    pairs = {b" a b ": b"two words ", b"a=b": b"c=d", b"line\nline": b"\nput x y\n", "ä".encode(): "日本".encode(), b"\xff\x80": b"\xfe\n"}
    for key, value in pairs.items():
        kv(home, "put", os.fsdecode(key), os.fsdecode(value))
    for when in ("", "After a compaction, "):
        for key, value in pairs.items():
            if (got := kv(home, "get", os.fsdecode(key), when=when)) != value + b"\n":
                fail(f"{when}the key {short(key)} should have the value {short(value)}, but get prints {short(got)}.")
        kv(home, "compact")


def test_the_limits_of_keys_and_values(home):
    kv(home, "put", "k" * 1000, "v" * 100000)
    kv(home, "put", "k", "")
    holds(home, **{"k" * 1000: "v" * 100000, "k": ""})
    for key, value in (("", "v"), ("k" * 1001, "v"), ("k", "v" * 100001)):
        kv(home, "put", key, value, status=2, when=f"With a key of {len(key)} and a value of {len(value)} bytes: ")
    holds(home, **{"k" * 1000: "v" * 100000, "k": ""})


def test_a_command_that_does_not_exist(home):
    for command in (["fetch", "color"], ["get"], ["put", "color"], ["compact", "color"]):
        kv(home, *command, status=2)


def test_the_last_record_is_cut_anywhere(home, tmp_path):
    kv(home, "put", "color", "red")
    kv(home, "put", "shape", "round")
    path, start, end = journal(home, "put", "color", "blue")
    whole = path.read_bytes()
    for length in range(start + 1, end):
        path.write_bytes(whole[:length])
        when = f"The last record has {length - start} of its {end - start} bytes: "
        holds(home, when, color="red", shape="round")
        kv(home, "put", "size", "10", when=when)
        holds(home, when + "after another put, ", color="red", shape="round", size="10")


def test_a_deletion_and_a_compaction_behind_a_cut_record(home):
    kv(home, "put", "color", "red")
    path, start, end = journal(home, "put", "shape", "round")
    whole = path.read_bytes()
    for length in range(start + 1, end, 3):
        when = f"The last record has {length - start} of its {end - start} bytes: "
        path.write_bytes(whole[:length])
        kv(home, "delete", "color", when=when)
        holds(home, when + "after a deletion, ", color=None, shape=None)
        path.write_bytes(whole[:length])
        shutil.copytree(home, copy := home.parent / f"copy{length}")
        kv(copy, "compact", when=when)
        kv(copy, "put", "size", "10", when=when)
        holds(copy, when + "after a compaction and another put, ", color="red", shape=None, size="10")


def test_a_damaged_byte_in_front_of_other_records(home):
    kv(home, "put", "color", "red")
    path, start, end = journal(home, "put", "shape", "round")
    kv(home, "put", "size", "10")
    whole = path.read_bytes()
    for at in range(start, end):
        for flip in (0x01, 0x80):
            path.write_bytes(whole[:at] + bytes([whole[at] ^ flip]) + whole[at + 1 :])
            kv(home, "get", "size", status=2, when=f"Byte {at - start} of the second of three records was changed: ")


def test_no_command_works_on_a_damaged_journal(home):
    kv(home, "put", "color", "red")
    path, _, _ = journal(home, "put", "shape", "round")
    kv(home, "put", "size", "10")
    bad = path.read_bytes().replace(b"round", b"sound")
    if b"sound" not in bad:
        fail("The value round does not stand in the journal as it is.")
    path.write_bytes(bad)
    for command in ("get color", "get shape", "get white", "put color blue", "delete size", "compact"):
        kv(home, *command.split(), status=2, when="The second of three records was changed: ")
        if path.read_bytes() != bad:
            fail(f"kv {command} has changed the damaged journal.")


def test_damage_in_a_compacted_store(home):
    values = {"color": "a rather long red", "shape": "a rather long round", "size": "a rather long ten"}
    for key, value in values.items():
        kv(home, "put", key, value)
    kv(home, "compact")
    for path in [f for f in home.rglob("*") if f.is_file()]:
        whole = path.read_bytes()
        places = sorted(whole.find(v.encode()) for v in values.values())
        if places[0] >= 0:
            path.write_bytes(whole[: places[0]] + b"A" + whole[places[0] + 1 :])
            for key in values:
                kv(home, "get", key, status=2, when="After a compaction the first of three values was changed: ")
            return
    fail("After a compaction there is no file in which the values stand as they are.")


if CAN_WATCH:

    def killed(home, *args):
        """Runs the command on copies of this store and kills it at its first change, then at its second, and so on."""
        for stop in range(1, 100):
            shutil.copytree(home, copy := home.parent / f"killed{stop}")
            r, changes = watched(*args, stop=stop, cwd=copy)
            if r.returncode != STOPPED:
                if stop == 1:
                    fail(f"{words(*args)} has changed nothing on the disk.")
                return
            yield copy, changes, f"{words(*args)} was killed at its change number {stop}: {changes[-1]}. After that, "

    def test_a_put_is_killed_at_any_change(home):
        kv(home, "put", "color", "red")
        kv(home, "put", "shape", "round")
        for copy, _, when in killed(home, "put", "color", "blue"):
            if (got := kv(copy, "get", "color", when=when)) not in (b"red\n", b"blue\n"):
                fail(f"{when}the color is {short(got)}. It should be red or blue.")
            kv(copy, "put", "size", "10", when=when)
            holds(copy, when, shape="round", size="10", color=got.decode()[:-1])

    def test_the_first_put_of_all_is_killed_at_any_change(home):
        for copy, _, when in killed(home, "put", "color", "red"):
            r = run("get", "color", cwd=copy)
            if (r.returncode, r.stdout) not in ((0, b"red\n"), (1, b"")):
                fail(f"{when}kv get color ends with status {r.returncode} and prints {short(r.stdout)}.")
            kv(copy, "put", "shape", "round", when=when)
            holds(copy, when, shape="round")

    def test_a_compaction_is_killed_at_any_change(home):
        for command in ("put color red", "put shape round", "compact", "put color blue", "put size 10", "delete shape"):
            kv(home, *command.split())
        for copy, _, when in killed(home, "compact"):
            holds(copy, when, color="blue", shape=None, size="10")
            kv(copy, "put", "size", "11", when=when)
            kv(copy, "compact", when=when)
            holds(copy, when + "and after another put and compact, ", color="blue", shape=None, size="11")

    @pytest.mark.parametrize("command", ["put size 10", "put color blue", "delete color", "compact"])
    @pytest.mark.parametrize("mode, what", [("sync", "fsync"), ("write", "write")], ids=["fsync", "write"])
    def test_no_promise_after_a_failed(home, mode, what, command):
        kv(home, "put", "color", "red")
        kv(home, "put", "shape", "round")
        r, changes = watched(*command.split(), mode=mode, cwd=home)
        if not any(c.what == mode for c in changes):
            fail(f"kv {command} has never called {what}.")
        if r.returncode != 2:
            fail(f"{what} failed, but kv {command} ended with status {r.returncode} instead of 2.")
        holds(home, f"After a failed {what} in kv {command}, ", shape="round")

    def test_a_write_may_take_only_some_of_the_bytes(home):
        for command in ("put color red", "put shape round", "compact"):
            r, _ = watched(*command.split(), mode="short", cwd=home)
            assert r.returncode == 0
        holds(home, color="red", shape="round")

    def survives(home, *args, before=(), when=""):
        old = {f for f in home.rglob("*")}
        r, changes = watched(*args, cwd=home)
        assert r.returncode == 0
        for i, c in enumerate(changes):
            # What is there may only go when all that takes its place is safe.
            if c.what in ("truncate", "unlink") and c.path in old and (why := power_cut(changes[:i])):
                fail(f"{when}{words(*args)} came too early to this change: {c}. {why}")
        if why := power_cut([*before, *changes]):
            fail(f"{when}{words(*args)} ended with status 0. {why}")

    def test_what_was_confirmed_survives_a_power_cut(home):
        for command in ("put color red", "put color blue", "delete color", "put shape round", "compact", "put size 10", "compact"):
            survives(home, *command.split())

    @pytest.mark.parametrize("command", ["put shape round", "delete color"])
    def test_a_promise_after_a_killed_run_holds_too(home, command):
        if command == "delete color":
            survives(home, "put", "color", "red")
        for copy, changes, when in killed(home, *command.split()):
            done = changes if changes[-1].what == "write" else changes[:-1]
            survives(copy, *command.split(), before=done, when=when)
