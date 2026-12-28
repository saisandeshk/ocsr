import itertools
import time

import numpy as np

from _load import load_solution

runs = load_solution(__file__).runs


def slow(values):
    """One run after the other."""
    starts, lengths, kinds, i = [], [], [], 0
    for kind, group in itertools.groupby(values):
        n = len(list(group))
        starts.append(i)
        lengths.append(n)
        kinds.append(kind)
        i += n
    return starts, lengths, kinds


def as_lists(parts):
    return tuple(p.tolist() for p in parts)


def test_the_four_runs_of_the_page():
    assert as_lists(runs(np.array([1, 1, 1, 0, 0, 2, 2, 1]))) == (
        [0, 3, 5, 7],
        [3, 2, 2, 1],
        [1, 0, 2, 1],
    )


def test_everything_is_one_run():
    assert as_lists(runs(np.array([7, 7, 7]))) == ([0], [3], [7])


def test_every_number_is_a_run():
    assert as_lists(runs(np.array([1, 2, 1]))) == ([0, 1, 2], [1, 1, 1], [1, 2, 1])


def test_a_single_number_and_none():
    assert as_lists(runs(np.array([5]))) == ([0], [1], [5])
    assert as_lists(runs(np.array([], dtype=int))) == ([], [], [])


def test_a_run_of_zeros_at_the_beginning_and_the_end():
    assert as_lists(runs(np.array([0, 0, 4, 0]))) == ([0, 2, 3], [2, 1, 1], [0, 4, 0])


def test_other_kinds_of_values():
    starts, lengths, kinds = runs(np.array([True, True, False]))
    assert kinds.dtype == bool and lengths.tolist() == [2, 1]
    assert runs(np.array(["a", "b", "b"]))[2].tolist() == ["a", "b"]


def test_the_lengths_put_the_numbers_together_again():
    values = np.random.default_rng(0).integers(0, 3, size=200)
    starts, lengths, kinds = runs(values)
    assert np.array_equal(np.repeat(kinds, lengths), values) and as_lists(
        (starts, lengths, kinds)
    ) == slow(values.tolist())


def test_ten_million_numbers():
    values = np.random.default_rng(1).integers(0, 2, size=10_000_000)
    start = time.thread_time()
    runs(values)
    took = time.thread_time() - start
    assert took < 1, f"{took:.1f} seconds"
