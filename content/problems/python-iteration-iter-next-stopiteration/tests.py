import random

from _load import load_solution

merge = load_solution(__file__).merge


class Task:
    """Compared by its time alone. Nothing but < is there."""

    def __init__(self, time, source):
        self.time, self.source = time, source

    def __lt__(self, other):
        return self.time < other.time


def test_two_sorted_lists():
    assert merge([1, 4, 9], [2, 3, 10]) == [1, 2, 3, 4, 9, 10]


def test_one_stream_ends_long_before_the_other():
    assert merge([5], [1, 2, 3]) == [1, 2, 3, 5]
    assert merge([1, 6, 7, 8], [5]) == [1, 5, 6, 7, 8]


def test_an_empty_stream():
    assert (
        merge([], [1, 2]) == [1, 2]
        and merge([1, 2], []) == [1, 2]
        and merge([], []) == []
    )


def test_streams_without_a_length():
    assert merge(iter([1, 3]), (n for n in (2, 4))) == [1, 2, 3, 4]


def test_items_that_look_like_nothing():
    assert merge([0, 0], [0]) == [0, 0, 0]
    assert merge(["", "a"], ["", "b"]) == ["", "", "a", "b"]
    assert merge([None], []) == [None] and merge([], [None, None]) == [None, None]


def test_of_equal_items_those_of_a_come_first():
    a, b = [Task(1, "a"), Task(2, "a")], [Task(1, "b"), Task(2, "b")]
    assert [(t.time, t.source) for t in merge(a, b)] == [
        (1, "a"),
        (1, "b"),
        (2, "a"),
        (2, "b"),
    ]


def test_the_lists_are_left_as_they_were():
    a, b = [1, 3], [2]
    merge(a, b)
    assert a == [1, 3] and b == [2]


def test_it_agrees_with_sorting_everything():
    rng = random.Random(0)
    for _ in range(200):
        a = sorted(rng.randrange(8) for _ in range(rng.randrange(7)))
        b = sorted(rng.randrange(8) for _ in range(rng.randrange(7)))
        assert merge(a, b) == sorted(a + b)
