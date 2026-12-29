import copy
import random
import time
from itertools import combinations

from _load import load_solution

mod = load_solution(__file__)
counterexample, determinants = mod.counterexample, mod.determinants


def table(names, *rows):
    return [dict(zip(names, row)) for row in rows]


def by_pairs(rows, left, right):
    """The same answer from all pairs of rows, in the order that is asked for."""
    for j in range(len(rows)):
        for i in range(j):
            a, b = rows[i], rows[j]
            if all(a[c] == b[c] for c in left) and any(a[c] != b[c] for c in right):
                return i, j
    return None


def random_table(rng, n, values=3):
    return [{c: rng.randrange(values) for c in "abcd"} for _ in range(n)]


def test_two_rows_that_contradict_each_other():
    rows = table("xy", (1, "a"), (2, "b"), (1, "a"), (2, "c"))
    assert counterexample(rows, ["x"], ["y"]) == (1, 3)
    assert counterexample(rows, ["y"], ["x"]) is None


def test_all_columns_on_the_left_have_to_agree():
    rows = table("xyz", (1, 1, 1), (1, 2, 2), (2, 1, 3), (1, 1, 1))
    assert counterexample(rows, ["x", "y"], ["z"]) is None
    assert counterexample(rows, ["x"], ["z"]) == (0, 1)
    assert counterexample(rows, ["y"], ["z"]) == (0, 2)


def test_one_different_column_on_the_right_is_enough():
    rows = table("xyz", (1, 5, 6), (1, 5, 7))
    assert counterexample(rows, ["x"], ["y"]) is None
    assert counterexample(rows, ["x"], ["y", "z"]) == (0, 1)


def test_nothing_on_the_left_means_the_same_everywhere():
    rows = table("xy", (1, 5), (2, 5), (3, 6))
    assert counterexample(rows, [], ["y"]) == (0, 2)
    assert counterexample([], ["x"], ["y"]) is None
    assert counterexample(rows[:1], [], ["y"]) is None


def test_missing_values_agree_with_each_other():
    rows = table("xy", (None, 1), (None, 2))
    assert counterexample(rows, ["x"], ["y"]) == (0, 1)
    rows = table("xy", (1, "Graz"), (1, None))
    assert counterexample(rows, ["x"], ["y"]) == (0, 1)
    assert counterexample(table("xy", (1, None), (1, None)), ["x"], ["y"]) is None


def test_random_tables_agree_with_all_pairs():
    rng = random.Random(0)
    found = 0
    for _ in range(300):
        rows = random_table(rng, rng.randint(0, 8))
        left, right = rng.sample("abcd", rng.randint(0, 3)), [rng.choice("abcd")]
        want = by_pairs(rows, left, right)
        assert counterexample(rows, left, right) == want
        found += want is not None
    assert 50 < found < 250


def test_only_the_smallest_sets_are_reported():
    rows = table("abc", (1, 1, 1), (1, 2, 2), (2, 1, 2), (2, 2, 1))
    # c is 1 exactly where a and b are equal: neither of them says it alone.
    assert determinants(rows, "c") == [("a", "b")]
    rows = table("abcd", (1, 1, 1, 9), (2, 2, 1, 8), (3, 2, 1, 8), (3, 2, 2, 8))
    assert determinants(rows, "d") == [("a",), ("b",)]


def test_a_column_that_never_changes_needs_nothing():
    rows = table("abc", (1, 1, 7), (2, 1, 7), (3, 2, 7))
    assert determinants(rows, "c") == [()]
    assert determinants(rows[:1], "a") == [()]


def test_no_set_is_enough_if_two_rows_differ_only_there():
    rows = table("abc", (1, 1, 1), (1, 1, 2))
    assert determinants(rows, "c") == []


def test_random_tables_agree_with_every_set_of_columns():
    rng = random.Random(1)
    for _ in range(150):
        rows = random_table(rng, rng.randint(1, 7))
        good = [
            s
            for n in range(4)
            for s in combinations("abc", n)
            if by_pairs(rows, s, "d") is None
        ]
        want = [s for s in good if not any(set(t) < set(s) for t in good)]
        assert determinants(rows, "d") == want


def test_the_rows_stay_as_they_were():
    rows = table("abc", (1, 1, 1), (1, 2, 2), (2, 1, 2))
    before = copy.deepcopy(rows)
    counterexample(rows, ["a"], ["b"])
    determinants(rows, "c")
    assert rows == before


def test_a_hundred_thousand_rows_take_one_pass():
    rows = [{"a": i, "b": i % 1000, "c": i % 100} for i in range(100_000)]
    start = time.thread_time()
    assert counterexample(rows, ["b"], ["c"]) is None
    assert counterexample(rows, ["c"], ["b"]) == (0, 100)
    assert time.thread_time() - start < 2
