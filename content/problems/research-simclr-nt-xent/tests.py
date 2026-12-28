import math
import warnings

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
nt_xent = _module.nt_xent
found = _module.found


def some(N, D, seed=0):
    return np.random.default_rng(seed).normal(size=(2 * N, D))


def by_formula(Z, temperature):
    total = 0.0
    for i in range(len(Z)):
        s = [Z[i] @ z / math.sqrt((Z[i] @ Z[i]) * (z @ z)) / temperature for z in Z]
        partner = i + 1 if i % 2 == 0 else i - 1
        total -= math.log(
            math.exp(s[partner]) / sum(math.exp(v) for j, v in enumerate(s) if j != i)
        )
    return total / len(Z)


def test_two_pictures_at_right_angles():
    # Each partner has the score 2, and the two others 0.
    got = nt_xent(np.array([[1.0, 0.0], [3.0, 0.0], [0.0, 1.0], [0.0, 2.0]]))
    assert np.isclose(got, math.log(1 + 2 * math.exp(-2))) and isinstance(got, float)


def test_agrees_with_the_formula():
    for N, D in ((2, 3), (3, 6), (5, 2)):
        Z = some(N, D, seed=N)
        for temperature in (0.2, 1.0):
            assert np.isclose(nt_xent(Z, temperature), by_formula(Z, temperature)), (
                N,
                D,
                temperature,
            )


def test_a_single_picture_has_nobody_to_confuse_it_with():
    assert np.isclose(nt_xent(np.array([[1.0, 2.0], [-3.0, 0.5]])), 0)


def test_the_same_vector_for_all_is_blind_guessing():
    for N in (2, 10):
        assert np.isclose(nt_xent(np.ones((2 * N, 3))), math.log(2 * N - 1)), N


def test_the_lengths_play_no_part():
    Z = some(4, 5, seed=1)
    assert np.isclose(nt_xent(Z), nt_xent(Z * np.arange(1, 9)[:, None]))


def test_tiny_temperatures_do_not_overflow():
    Z = np.array([[1.0, 0.0], [0.0, 1.0], [1.0, 0.0], [0.0, 1.0]])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        # The partner has the score 0, and a stranger 1000.
        assert np.isclose(nt_xent(Z, temperature=0.001), 1000)


def test_the_share_of_partners_that_are_found():
    angle = np.radians([0, 10, 50, 65, 12, 90])
    Z = np.column_stack([np.cos(angle), np.sin(angle)])
    # 0 finds 1, 2 finds 3 and 3 finds 2. But 1 finds 4, 4 finds 1 and 5 finds 3.
    assert np.isclose(found(Z), 0.5) and isinstance(found(Z), float)
    assert found(Z[:4]) == 1


def test_the_views_stay_as_they_were():
    Z = np.array([[3.0, 4.0], [1.0, 1.0]])
    nt_xent(Z)
    found(Z)
    assert Z.tolist() == [[3, 4], [1, 1]]
