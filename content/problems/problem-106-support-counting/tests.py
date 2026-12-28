import numpy as np

from _load import load_solution

_module = load_solution(__file__)
rule, pair_lifts = _module.rule, _module.pair_lifts


def _random(N=300, d=6, seed=0):
    rng = np.random.default_rng(seed)
    return (rng.random((N, d)) < np.linspace(0.2, 0.8, d)).astype(int)


def test_the_three_numbers_by_hand():
    # Item 0 is in 4 of 5 baskets, item 1 in 2, both in 1.
    baskets = np.array([[1, 1], [1, 0], [1, 0], [1, 0], [0, 1]])
    got = rule(baskets, [0], [1])
    assert len(got) == 3 and np.allclose(got, [1 / 5, 1 / 4, (1 / 4) / (2 / 5)])


def test_the_other_direction():
    baskets = np.array([[1, 1], [1, 0], [1, 0], [1, 0], [0, 1]])
    assert np.allclose(rule(baskets, [1], [0]), [1 / 5, 1 / 2, (1 / 2) / (4 / 5)])


def test_every_item_of_a_side_counts():
    # Items 0 and 1 are together in three baskets, two of which also hold 2 and 3.
    baskets = np.array(
        [
            [1, 1, 1, 1],
            [1, 1, 1, 1],
            [1, 1, 1, 0],
            [1, 0, 0, 1],
            [0, 1, 1, 1],
            [0, 0, 1, 1],
        ]
    )
    assert np.allclose(rule(baskets, [0, 1], [2, 3]), [2 / 6, 2 / 3, (2 / 3) / (4 / 6)])


def test_an_item_that_is_always_there():
    baskets = _random()
    baskets[:, 3] = 1
    support, confidence, lift = rule(baskets, [0], [3])
    assert (
        np.isclose(confidence, 1)
        and np.isclose(lift, 1)
        and np.isclose(support, baskets[:, 0].mean())
    )


def test_all_pairs_against_single_rules():
    baskets = _random(seed=1)
    want = [[rule(baskets, [i], [j])[2] for j in range(6)] for i in range(6)]
    got = pair_lifts(baskets)
    assert got.shape == (6, 6) and np.allclose(got, want)


def test_the_pairs_by_hand():
    baskets = np.array([[1, 1], [1, 0], [1, 0], [1, 0], [0, 1]])
    assert np.allclose(pair_lifts(baskets), [[5 / 4, 5 / 8], [5 / 8, 5 / 2]])


def test_truth_values_and_small_integers():
    baskets = _random(N=2000, seed=2)
    want = pair_lifts(baskets)
    for kind in (bool, np.int8, np.uint8, np.float32):
        assert np.allclose(pair_lifts(baskets.astype(kind)), want)
        assert np.allclose(
            rule(baskets.astype(kind), [0, 1], [4]), rule(baskets, [0, 1], [4])
        )


def test_independent_items_have_no_lift():
    lifts = pair_lifts(_random(N=100_000, seed=3))
    apart = ~np.eye(6, dtype=bool)
    assert np.allclose(lifts[apart], 1, atol=0.03)


def test_the_table_stays_as_it_was():
    baskets = _random(seed=4)
    before = baskets.copy()
    rule(baskets, [0], [1])
    pair_lifts(baskets)
    assert np.array_equal(baskets, before)
