import hashlib
import sys
import time

import numpy as np

from _load import load_solution

Distinct = load_solution(__file__).Distinct


def place(name):
    digest = hashlib.blake2b(name.encode(), digest_size=8).digest()
    return int.from_bytes(digest, "big") / 2**64


def summary(k, names):
    s = Distinct(k)
    for name in names:
        s.add(name)
    return s


def names(first, last):
    return [f"user:{i}" for i in range(first, last)]


def estimate(k, some):
    """The formula, from all places."""
    places = sorted({place(name) for name in some})
    return len(places) if len(places) < k else (k - 1) / places[k - 1]


def test_few_names_are_counted_exactly():
    s = Distinct(10)
    assert s.count() == 0
    for i, name in enumerate(names(0, 9), 1):
        s.add(name)
        assert s.count() == i
    assert isinstance(s.count(), float)


def test_the_formula_begins_with_k_places():
    for n in (4, 5, 6, 50):
        assert np.isclose(summary(5, names(0, n)).count(), estimate(5, names(0, n)))


def test_who_comes_again_is_not_counted_again():
    s = summary(4, ["a", "b", "a", "a", "b", "b"] * 20)
    assert s.count() == 2
    some = names(0, 300)
    assert summary(16, some * 3).count() == summary(16, some).count()


def test_the_order_makes_no_difference():
    some = names(0, 500)
    mixed = [some[i] for i in np.random.default_rng(0).permutation(500)]
    assert summary(32, some).count() == summary(32, mixed).count()


def test_the_estimate_is_right_on_average():
    # 200 groups of 2,000 names each. The typical error for k = 66 is 1/8.
    got = np.array(
        [summary(66, [f"{g}/{i}" for i in range(2000)]).count() for g in range(200)]
    )
    assert abs(got.mean() / 2000 - 1) < 0.03
    assert abs(got.std() / 2000 - 1 / 8) < 0.03


def test_a_merged_summary_equals_one_for_all_names():
    for ranges in (((0, 900), (600, 1500)), ((0, 5), (3, 9)), ((0, 3), (100, 900))):
        a, b = (summary(40, names(*r)) for r in ranges)
        everything = names(*ranges[0]) + names(*ranges[1])
        for joined in (a.merge(b), b.merge(a)):
            assert joined.count() == summary(40, everything).count()
            joined.add("one more")
            assert joined.count() == summary(40, [*everything, "one more"]).count()


def test_merging_changes_neither_of_the_two():
    a, b = summary(8, names(0, 6)), summary(8, names(4, 7))
    joined = a.merge(b)
    assert (a.count(), b.count(), joined.count()) == (6, 3, 7)
    a.add("somebody else")
    assert joined.count() == 7
    joined.add("and another one")
    assert a.count() == 7 and b.count() == 3


def test_the_overlap_of_few_names_is_exact():
    a, b = summary(20, names(0, 6)), summary(20, names(4, 10))
    assert np.isclose(a.overlap(b), 2 / 10)
    assert a.overlap(a) == 1.0 and a.overlap(summary(20, names(50, 60))) == 0.0
    assert Distinct(20).overlap(Distinct(20)) == 0.0
    assert a.count() == 6 and b.count() == 6


def test_the_overlap_looks_at_the_smallest_places_of_both_together():
    k, first, second = 30, names(0, 400), names(300, 1000)
    places = [{place(name) for name in some} for some in (first, second)]
    sample = sorted(places[0] | places[1])[:k]
    want = sum(u in places[0] and u in places[1] for u in sample) / k
    a, b = summary(k, first), summary(k, second)
    assert np.isclose(a.overlap(b), want) and np.isclose(b.overlap(a), want)


def test_the_overlap_of_many_names_is_close():
    a, b = summary(2000, names(0, 9000)), summary(2000, names(6000, 15000))
    assert abs(a.overlap(b) - 3000 / 15000) < 0.03


def size(x):
    """The memory of an object with all that it holds."""
    inside = list(vars(x).values()) if hasattr(x, "__dict__") else []
    if isinstance(x, (list, tuple, set, frozenset)):
        inside = list(x)
    elif isinstance(x, dict):
        inside = [*x.keys(), *x.values()]
    return sys.getsizeof(x) + sum(size(y) for y in inside)


def test_the_summary_stays_small():
    s = summary(50, names(0, 20_000))
    assert size(s) < 20_000


def test_two_hundred_thousand_names_are_fast():
    some = names(0, 200_000)
    start = time.thread_time()
    s = summary(1024, some)
    assert time.thread_time() - start < 3
    assert abs(s.count() / 200_000 - 1) < 0.15
