import random
import time

from _load import load_solution

mod = load_solution(__file__)
Node, Ranges, insert, kth = mod.Node, mod.Ranges, mod.insert, mod.kth


def contents(node, lo, hi):
    """All values of a tree in order. Checks the counts on the way."""
    if node is None:
        return []
    if hi - lo == 1:
        assert node.left is node.right is None
        return [lo] * node.count
    mid = (lo + hi) // 2
    values = contents(node.left, lo, mid) + contents(node.right, mid, hi)
    assert node.count == len(values)
    return values


def nodes(node):
    """The identities of all nodes of a tree."""
    return set() if node is None else {id(node)} | nodes(node.left) | nodes(node.right)


def build(values, size):
    versions = [None]
    for value in values:
        versions.append(insert(versions[-1], 0, size, value))
    return versions


def test_an_insert_counts_the_value_on_its_path():
    assert insert(None, 0, 1, 0) == Node(1)
    assert insert(None, 0, 4, 2) == Node(1, None, Node(1, Node(1), None))
    assert insert(None, 3, 6, 3) == Node(1, Node(1), None)
    assert insert(insert(None, 3, 6, 5), 3, 6, 5).count == 2


def test_every_version_keeps_its_values():
    rng = random.Random(1)
    for size in (1, 2, 7, 8, 100):
        values = [rng.randrange(size) for _ in range(60)]
        versions = build(values, size)
        for i, version in enumerate(versions):
            assert contents(version, 0, size) == sorted(values[:i])


def test_an_insert_makes_one_new_node_for_each_level():
    versions = build([5, 700, 701, 5, 0, 1023], 1024)
    for old, new in zip(versions, versions[1:]):
        assert len(nodes(new) - nodes(old)) == 11
    assert versions[4].right is versions[3].right


def test_kth_sees_only_what_was_added_in_between():
    values = [4, 9, 4, 0, 7, 7, 2, 9]
    versions = build(values, 10)
    for i in range(len(values)):
        for j in range(i + 1, len(values) + 1):
            found = [kth(versions[i], versions[j], 0, 10, k) for k in range(j - i)]
            assert found == sorted(values[i:j])


def test_kth_works_for_an_interval_that_begins_anywhere():
    versions = [None]
    for value in (-3, 5, -7, 5):
        versions.append(insert(versions[-1], -7, 6, value))
    assert [kth(versions[1], versions[4], -7, 6, k) for k in range(3)] == [-7, 5, 5]


def test_ranges_takes_any_numbers_and_returns_them():
    values = [2.5, -1, 1e9, 2.5, 0, -1]
    ranges = Ranges(values)
    assert values == [2.5, -1, 1e9, 2.5, 0, -1]
    assert [ranges.kth(0, 6, k) for k in range(6)] == [-1, -1, 0, 2.5, 2.5, 1e9]
    assert [ranges.kth(2, 4, k) for k in range(2)] == [2.5, 1e9]
    assert Ranges([7]).kth(0, 1, 0) == 7


def test_below_counts_for_numbers_that_do_not_occur():
    values = [2.5, -1, 1e9, 2.5, 0, -1]
    ranges = Ranges(values)
    for x in (-5, -1, -0.5, 0, 1, 2.5, 3, 1e9, 1e10):
        for i in range(7):
            for j in range(i, 7):
                assert ranges.below(i, j, x) == sum(v < x for v in values[i:j])


def test_random_lists_agree_with_sorting_each_part():
    rng = random.Random(2)
    for n in (1, 2, 3, 40, 100):
        values = [rng.randint(-30, 30) / 4 for _ in range(n)]
        ranges = Ranges(values)
        for _ in range(150):
            i, j = sorted(rng.sample(range(n + 1), 2))
            k, x = rng.randrange(j - i), rng.randint(-32, 32) / 4
            assert ranges.kth(i, j, k) == sorted(values[i:j])[k]
            assert ranges.below(i, j, x) == sum(v < x for v in values[i:j])


def test_many_questions_about_a_long_list_are_quick():
    rng = random.Random(3)
    n = 10_000
    values = [rng.random() for _ in range(n)]
    ranges = Ranges(values)
    begin = time.thread_time()
    for _ in range(5000):
        i = rng.randrange(n // 2)
        median = ranges.kth(i, i + n // 2, n // 4)
        assert ranges.below(i, i + n // 2, median) == n // 4
    assert time.thread_time() - begin < 1
