import itertools

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
joint_probability, ask = mod.joint_probability, mod.ask


import numpy as np
import pytest

LAWN = [[], [0], [1, 0]]
TABLES = [
    np.array([0.8, 0.2]),
    np.array([[0.6, 0.4], [0.99, 0.01]]),
    np.array([[[1.0, 0.0], [0.2, 0.8]], [[0.1, 0.9], [0.01, 0.99]]]),
]


def random_network(seed):
    """Four variables with 2, 3, 2 and 4 values. The parents of 0 are 3 and 1."""
    rng = np.random.default_rng(seed)
    sizes, parents = [2, 3, 2, 4], [[3, 1], [], [0], [1]]
    tables = [
        rng.dirichlet(np.ones(n), size=[sizes[p] for p in above])
        for n, above in zip(sizes, parents)
    ]
    return sizes, parents, tables


def test_a_product_of_three_numbers():
    got = joint_probability([1, 0, 1], LAWN, TABLES)
    assert got == pytest.approx(0.2 * 0.99 * 0.8) and type(got) is float


def test_the_parents_stand_in_the_order_of_the_list():
    # tables[2][s, r, w] with s = 1 and r = 0.
    assert joint_probability([0, 1, 0], LAWN, TABLES) == pytest.approx(0.8 * 0.4 * 0.1)


def test_all_assignments_add_up_to_one():
    sizes, parents, tables = random_network(0)
    every = [
        joint_probability(list(x), parents, tables)
        for x in itertools.product(*map(range, sizes))
    ]
    assert sum(every) == pytest.approx(1) and min(every) >= 0


def test_without_knowledge_a_root_has_its_own_table():
    assert np.allclose(ask(0, {}, LAWN, TABLES), [0.8, 0.2])


def test_wet_grass_makes_rain_more_likely():
    wet = 0.8 * 0.4 * 0.9 + 0.2 * 0.99 * 0.8 + 0.2 * 0.01 * 0.99
    rain = 0.2 * 0.99 * 0.8 + 0.2 * 0.01 * 0.99
    assert np.allclose(ask(0, {2: 1}, LAWN, TABLES), [1 - rain / wet, rain / wet])


def test_the_sprinkler_explains_it_away():
    # Two causes that know nothing of each other.
    parents = [[], [], [0, 1]]
    tables = [
        np.array([0.9, 0.1]),
        np.array([0.8, 0.2]),
        np.array([[[1, 0], [0, 1]], [[0, 1], [0, 1]]], dtype=float),
    ]
    alone, wet, both = (
        ask(0, known, parents, tables)[1] for known in ({1: 1}, {2: 1}, {2: 1, 1: 1})
    )
    assert (
        alone == pytest.approx(0.1)
        and wet == pytest.approx(0.1 / 0.28)
        and both == pytest.approx(0.1)
    )


def test_each_question_agrees_with_the_whole_table():
    sizes, parents, tables = random_network(1)
    whole = np.zeros(sizes)
    for x in itertools.product(*map(range, sizes)):
        whole[x] = np.prod(
            [tables[i][(*(x[p] for p in parents[i]), x[i])] for i in range(4)]
        )
    part = whole[:, :, 1, 3].sum(axis=0)
    assert np.allclose(ask(1, {2: 1, 3: 3}, parents, tables), part / part.sum())
    part = whole[1].sum(axis=(0, 1))
    got = ask(3, {0: 1}, parents, tables)
    assert got.shape == (4,) and np.allclose(got, part / part.sum())


def test_what_is_known_stays_as_it_is():
    known = {2: 1}
    ask(0, known, LAWN, TABLES)
    assert known == {2: 1} and LAWN == [[], [0], [1, 0]]
