import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
Table, Conflict = mod.Table, mod.Conflict


class Store:
    """A store in which others are at work. `rivals` are written just before a put."""

    def __init__(self, rivals=()):
        self.objects, self.rivals, self.log = {}, list(rivals), []

    def put_new(self, name, content):
        if self.rivals:
            free = max(self.objects, default=-1) + 1
            self.objects[free] = self.rivals.pop(0)
        if name in self.objects:
            return False
        assert name == len(self.objects), "there is a gap in the log"
        self.objects[name] = content
        return True

    def get(self, name):
        return self.objects.get(name)


def entry(added="", removed=""):
    return frozenset(added), frozenset(removed)


def test_a_new_table_is_empty():
    table = Table(Store())
    assert table.version() == -1 and table.files() == set() == table.files(-1)


def test_files_come_in_and_go_out():
    store = Store()
    table = Table(store)
    assert table.commit(-1, ["x", "y"]) == 0
    assert table.commit(0, {"z"}, ["x"]) == 1
    assert store.objects == {0: entry("xy"), 1: entry("z", "x")}
    assert [table.files(v) for v in (-1, 0, 1)] == [set(), {"x", "y"}, {"y", "z"}]
    assert table.files() == {"y", "z"} and table.version() == 1


def test_a_file_that_comes_back_under_its_name():
    table = Table(Store())
    table.commit(-1, "a")
    table.commit(0, "b", "a")
    table.commit(1, "a", "b")
    assert table.files() == {"a"} and table.files(1) == {"b"}


def test_additions_go_behind_those_of_others():
    store = Store([entry("p"), entry("q", "a"), entry("r")])
    store.objects[0] = entry("a")
    assert Table(store).commit(0, "n") == 4
    assert Table(store).files() == set("pqrn")


def test_two_that_remove_the_same_file():
    store = Store()
    store.objects = {0: entry("abc"), 1: entry("m", "ab"), 2: entry("n", "c")}
    before = dict(store.objects)
    with pytest.raises(Conflict) as error:
        Table(store).commit(0, "z", ["c", "b", "a"])
    assert str(error.value) == "a" and store.objects == before
    assert Table(store).commit(2, "z", "m") == 3


def test_what_happened_before_the_base_is_no_conflict():
    store = Store()
    store.objects = {0: entry("a"), 1: entry("b", "a"), 2: entry("a", "b")}
    assert Table(store).commit(2, "c", "a") == 3
    assert Table(store).files() == {"c"}


def test_a_rival_in_the_last_moment_is_looked_at():
    store = Store([entry("m", "a")])
    store.objects[0] = entry("ab")
    with pytest.raises(Conflict):
        Table(store).commit(0, "z", "a")
    assert len(store.objects) == 2
    store = Store([entry("m", "a")])
    store.objects[0] = entry("ab")
    assert Table(store).commit(0, "z", "b") == 2


def test_a_table_opened_twice_sees_the_same():
    store = Store()
    one, two = Table(store), Table(store)
    one.commit(-1, "a")
    two.commit(-1, "b")
    assert one.files() == two.files() == {"a", "b"} and one.version() == 1


def test_every_row_is_there_once_whatever_happens():
    rng = random.Random(9)
    refused = 0
    for _ in range(60):
        store, rows, number, open_ = Store(), {}, 0, []
        table = Table(store)
        for step in range(50):
            if rng.random() < 0.5 or not open_:
                base = table.version()
                there = sorted(table.files(base))
                gone = rng.sample(there, min(len(there), rng.randrange(3)))
                number += 1
                # A new file has all rows of those it replaces, and one of its own.
                content = {step}.union(*(rows[f] for f in gone))
                rows[f"f{number}"] = content
                open_.append((base, f"f{number}", gone, step))
            else:
                base, name, gone, row = open_.pop(rng.randrange(len(open_)))
                try:
                    table.commit(base, [name], gone)
                except Conflict:
                    refused += 1
        everything = [row for name in table.files() for row in rows[name]]
        assert len(everything) == len(set(everything))
    assert refused > 50
