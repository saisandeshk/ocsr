import random

from _load import load_solution

mod = load_solution(__file__)
first_at_least, between = mod.first_at_least, mod.between


class Watched(list):
    """A list that counts how many of its entries were looked at."""

    looks = 0

    def __getitem__(self, i):
        self.looks += len(range(*i.indices(len(self)))) if isinstance(i, slice) else 1
        return super().__getitem__(i)

    def __iter__(self):
        for i in range(len(self)):
            yield self[i]


def test_a_value_that_is_there():
    assert [first_at_least([10, 20, 30, 40], x) for x in (10, 20, 30, 40)] == [
        0,
        1,
        2,
        3,
    ]


def test_a_value_between_two_entries():
    assert first_at_least([10, 20, 30, 40], 25) == 2


def test_the_two_ends_of_the_list():
    assert first_at_least([10, 20, 30], 1) == 0
    assert first_at_least([10, 20, 30], 31) == 3
    assert first_at_least([], 5) == 0


def test_the_first_of_several_equal_entries():
    assert first_at_least([1, 7, 7, 7, 7, 7, 9], 7) == 1
    assert first_at_least([7] * 100, 7) == 0


def test_a_range_begins_with_low_and_ends_before_high():
    times = [1, 2, 2, 3, 5, 5, 8]
    assert between(times, 2, 5) == (1, 4)
    assert between(times, 0, 100) == (0, 7)


def test_an_empty_range_gives_nothing():
    times = [1, 2, 2, 3, 8]
    for low, high in ((4, 8), (2, 2), (5, 3), (9, 12)):
        start, stop = between(times, low, high)
        assert times[start:stop] == []


def test_it_agrees_with_counting_on_many_lists():
    rng = random.Random(0)
    for n in range(40):
        times = sorted(rng.randrange(15) for _ in range(n))
        for x in range(-1, 16):
            assert first_at_least(times, x) == sum(t < x for t in times)


def test_texts_and_floats_can_be_searched():
    days = ["2026-01-30", "2026-02-01", "2026-02-14", "2026-03-01"]
    assert between(days, "2026-02", "2026-03") == (1, 3)
    assert first_at_least([0.1, 0.25, 0.5], 0.3) == 2


def test_twenty_looks_are_enough_for_a_million():
    times = Watched(range(0, 2_000_000, 2))
    for x in (-1, 0, 777_777, 1_234_568, 1_999_998, 5_000_000):
        times.looks = 0
        assert first_at_least(times, x) == min(max(0, (x + 1) // 2), 1_000_000)
        assert times.looks <= 20
