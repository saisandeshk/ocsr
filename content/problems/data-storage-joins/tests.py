import random

import pytest

from _load import load_solution

S = load_solution(__file__)


class WatchedDisk(S.Disk):
    """Also remembers in which order things happened."""

    def __init__(self):
        super().__init__()
        self.log = []

    def append(self, name, row):
        self.log.append(("append", name))
        super().append(name, row)

    def read(self, name):
        self.log.append(("read", name))
        return iter(list(self.files.get(name, [])))


def by_hand(small, large):
    return sorted((*a, *b[1:]) for a in small for b in large if a[0] == b[0])


def table(rng, name, rows, keys):
    return [(rng.randrange(keys), f"{name} {n}") for n in range(rows)]


def test_partners_find_each_other():
    got = S.join([(1, "a"), (2, "b")], [(2, "x"), (1, "y")], 2, S.Disk())
    assert sorted(got) == [(1, "a", "y"), (2, "b", "x")]


def test_rows_without_a_partner_are_left_out():
    assert list(
        S.join([(1, "a"), (5, "b")], [(2, "x"), (1, "y"), (6, "z")], 3, S.Disk())
    ) == [(1, "a", "y")]
    assert (
        list(S.join([], [(2, "x")], 3, S.Disk()))
        == list(S.join([(2, "x")], [], 3, S.Disk()))
        == []
    )


def test_a_key_can_occur_several_times_in_both_tables():
    small, large = (
        [("k", 1), ("k", 2), ("m", 3)],
        [("k", 7), ("m", 8), ("k", 9), ("m", 9)],
    )
    assert sorted(S.join(small, large, 4, S.Disk())) == by_hand(small, large)


def test_rows_can_have_any_number_of_columns():
    assert list(S.join([(1, "a", 10)], [(1, "x", 20, None)], 2, S.Disk())) == [
        (1, "a", 10, "x", 20, None)
    ]
    assert list(S.join([(1,)], [(1,), (1,)], 2, S.Disk())) == [(1,), (1,)]


@pytest.mark.parametrize("parts", [1, 2, 7, 50])
def test_the_result_does_not_depend_on_the_number_of_parts(parts):
    rng = random.Random(parts)
    small, large = table(rng, "s", 120, 80), table(rng, "l", 400, 100)
    assert sorted(S.join(iter(small), iter(large), parts, S.Disk())) == by_hand(
        small, large
    )


def test_everything_is_written_before_something_is_read():
    disk = WatchedDisk()
    list(
        S.join(
            ((n, "s") for n in range(50)), ((n % 50, "l") for n in range(200)), 5, disk
        )
    )
    kinds = [kind for kind, _ in disk.log]
    assert kinds.count("append") == 250, "each row is written once"
    assert "append" not in kinds[kinds.index("read") :], (
        "a row was written after the reading had begun"
    )


def test_only_one_part_of_the_small_table_is_in_memory():
    disk = WatchedDisk()
    list(
        S.join(
            [(n, "s") for n in range(1000)],
            [(n % 1000, "l") for n in range(3000)],
            10,
            disk,
        )
    )
    of_small = {
        name: len(rows) for name, rows in disk.files.items() if rows[0][1] == "s"
    }
    assert of_small, "nothing of `small` was written to the disk"
    assert not any(row[1] == "l" for name in of_small for row in disk.files[name]), (
        "a file has rows of both tables"
    )
    assert max(of_small.values()) < 200, (
        "one part has far more than a tenth of the rows"
    )
    in_memory = 0
    for kind, name in disk.log:
        if kind == "read":
            in_memory = in_memory + of_small[name] if name in of_small else 0
            assert in_memory < 200, (
                "a second part of `small` was read before the first one was done"
            )
