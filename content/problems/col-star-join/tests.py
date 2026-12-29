import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
star_sum, Column = mod.star_sum, mod.Column


def small():
    keys = {
        "color": Column(np.array([0, 1, 2, 1, 0, 1, 2, 1])),
        "town": Column(np.array([3, 3, 0, 1, 2, 0, 3, 3])),
    }
    amount = Column(np.array([1, 2, 4, 8, 16, 32, 64, 128]))
    return keys, amount


def test_a_sum_by_hand():
    keys, amount = small()
    passes = {
        "color": np.array([False, True, False]),
        "town": np.array([True, False, False, True]),
    }
    # Sales 1, 5 and 7 have color 1 and town 0 or 3.
    result = star_sum(keys, passes, ("town", np.array([1, 0, 0, 0])), amount)
    assert result.tolist() == [130, 32]


def test_groups_without_sales_are_there():
    keys, amount = small()
    passes = {"color": np.array([True, False, False]), "town": np.ones(4, bool)}
    result = star_sum(keys, passes, ("color", np.array([2, 0, 4])), amount)
    assert result.tolist() == [0, 0, 17, 0, 0]


def test_nothing_is_left_at_the_end():
    keys, amount = small()
    passes = {"color": np.ones(3, bool), "town": np.zeros(4, bool)}
    result = star_sum(keys, passes, ("color", np.array([0, 1, 1])), amount)
    assert result.tolist() == [0, 0]
    assert keys["town"].count <= 8 and keys["color"].count == 0 and amount.count == 0


def random_star(rng, n):
    sizes = {name: int(rng.integers(2, 60)) for name in "abcd"}
    values = {name: rng.integers(0, size, n) for name, size in sizes.items()}
    passes = {
        name: rng.random(size) < rng.choice([0.1, 0.4, 0.9])
        for name, size in sizes.items()
    }
    return sizes, values, passes


def test_random_stars_against_complete_rows():
    rng = np.random.default_rng(1)
    for _ in range(40):
        n = int(rng.integers(1, 400))
        sizes, values, passes = random_star(rng, n)
        name = str(rng.choice(list("abcd")))
        groups, money = rng.integers(0, 5, sizes[name]), rng.random(n)
        want = np.zeros(groups.max() + 1)
        for i in range(n):
            if all(passes[c][values[c][i]] for c in "abcd"):
                want[groups[values[name][i]]] += money[i]
        columns = {c: Column(v) for c, v in values.items()}
        result = star_sum(columns, passes, (name, groups), Column(money))
        assert result == pytest.approx(want)


def test_each_column_is_read_only_where_it_is_needed():
    rng = np.random.default_rng(2)
    for _ in range(20):
        sizes, values, passes = random_star(rng, 3000)
        shares = {c: float(p.mean()) for c, p in passes.items()}
        if len(set(shares.values())) < 4:
            continue
        columns, amount = (
            {c: Column(v) for c, v in values.items()},
            Column(np.ones(3000)),
        )
        star_sum(columns, passes, ("a", np.zeros(sizes["a"], int)), amount)
        left, want = np.ones(3000, bool), {}
        for c in sorted(shares, key=shares.get):
            want[c] = int(left.sum())
            left &= passes[c][values[c]]
        end = int(left.sum())
        assert amount.count == end
        assert columns["a"].count in (want["a"], want["a"] + end)
        assert all(columns[c].count == want[c] for c in "bcd")


def test_whole_numbers_and_fractions_give_floats():
    keys, amount = small()
    passes = {"color": np.ones(3, bool), "town": np.ones(4, bool)}
    result = star_sum(keys, passes, ("color", np.zeros(3, int)), amount)
    assert result.dtype == float and result.tolist() == [255]
