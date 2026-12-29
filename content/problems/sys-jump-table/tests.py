import random

from _load import load_solution

mod = load_solution(__file__)
table, jump, plan = mod.table, mod.jump, mod.plan


class Once(int):
    """A number that counts how often a result of it is compared."""

    compared = 0

    def __sub__(self, other):
        return Once(int(self) - int(other))

    def __mod__(self, other):
        return Once(int(self) % int(other))

    def _count(name):
        def compare(self, other):
            Once.compared += 1
            return getattr(int, name)(int(self), int(other))

        return compare

    __lt__, __le__ = _count("__lt__"), _count("__le__")
    __gt__, __ge__ = _count("__gt__"), _count("__ge__")


def random_cases(rng, low, high, n):
    """Cases with n different values, two values on average for each."""
    values = rng.sample(range(low, high + 1), n)
    cases = [([], f"L{i}") for i in range(n // 2 + 1)]
    for value in values:
        rng.choice(cases)[0].append(value)
    return cases


def by_search(cases, x, default):
    return next((code for values, code in cases if x in values), default)


def test_a_table_with_a_gap():
    cases = [([7], "C"), ([4, 5], "A")]
    assert table(cases, "none") == (4, 7, ["A", "A", "none", "C"])
    assert table([([-3], "only")], "none") == (-3, -3, ["only"])


def test_values_on_both_sides_lead_to_the_default():
    low, high, targets = table([([-2, 0], "A"), ([1], "B")], "none")
    got = [jump(x, low, high, targets, "none") for x in range(-5, 5)]
    assert got == ["none"] * 3 + ["A", "none", "A", "B"] + ["none"] * 3


def test_the_ends_of_the_int_range():
    low, high, targets = table([([2**31 - 2, 2**31 - 1], "A")], "none")
    ends = [jump(x, low, high, targets, "none") for x in (-(2**31), 0, 2**31 - 1)]
    assert ends == ["none", "none", "A"]
    low, high, targets = table([([-(2**31)], "A"), ([-(2**31) + 1], "B")], "none")
    ends = [jump(x, low, high, targets, "none") for x in (-(2**31), 1, 2**31 - 1)]
    assert ends == ["A", "none", "none"]


def test_every_value_agrees_with_a_search():
    rng = random.Random(0)
    for _ in range(60):
        cases = random_cases(rng, -20, 40, rng.randint(1, 30))
        low, high, targets = table(cases, "none")
        assert len(targets) == high - low + 1
        for x in range(-30, 50):
            assert jump(x, low, high, targets, "none") == by_search(cases, x, "none")


def test_one_comparison_is_enough():
    low, high, targets = table([([10, 11, 12, 13], "A")], "none")
    for x in (3, 10, 12, 99):
        Once.compared = 0
        jump(Once(x), low, high, targets, "none")
        assert Once.compared <= 1


def test_values_close_together_make_one_table():
    assert plan([([5, 1], "A"), ([3], "B"), ([2, 7], "C")]) == [[1, 2, 3, 5, 7]]
    # 4 values in a range of 10 fill exactly the part 0.4, and in 11 they do not.
    assert plan([([0, 1, 2, 9], "A")]) == [[0, 1, 2, 9]]
    assert plan([([0, 1, 2, 10], "A")]) == [[0], [1], [2], [10]]


def test_few_or_scattered_values_are_compared_one_by_one():
    assert plan([([1, 2, 3], "A")]) == [[1], [2], [3]]
    values = [10**k for k in range(8)]
    assert plan([(values, "A")]) == [[v] for v in values]


def test_a_mixture_of_tables_and_comparisons():
    values = [-500, 1, 2, 3, 4, 200, 900, 901, 902, 903, 904, 5000]
    want = [[-500], [1, 2, 3, 4], [200], [900, 901, 902, 903, 904], [5000]]
    random.Random(1).shuffle(values)
    assert plan([(values, "A")]) == want


def test_a_longer_group_counts_even_if_a_shorter_one_fails():
    # 0, 1, 8, 12 fill 4 of 13 places, too few. With 13, 14, 15 it is 7 of 16.
    values = [0, 1, 8, 12, 13, 14, 15]
    assert plan([(values, "A")]) == [values]
    assert plan([(values, "A")], density=0.5) == [[0], [1], [8, 12, 13, 14, 15]]


def test_the_density_can_be_chosen():
    values = [0, 2, 4, 6, 8, 10]
    assert plan([(values, "A")], density=0.5) == [values]
    assert plan([(values, "A")], density=0.9) == [[v] for v in values]
