import math

import numpy as np

from _load import load_solution

triangular_lr = load_solution(__file__).triangular_lr


def test_one_cycle_goes_up_and_down():
    assert [round(float(triangular_lr(i, 1.0, 4.0, 3)), 9) for i in range(7)] == [
        1,
        2,
        3,
        4,
        3,
        2,
        1,
    ]


def test_the_cycles_repeat_without_a_pause():
    got = triangular_lr(np.arange(9), 0.0, 1.0, 2)
    assert np.allclose(got, [0, 0.5, 1, 0.5, 0, 0.5, 1, 0.5, 0])


def test_the_peak_shrinks_from_cycle_to_cycle_and_the_base_stays():
    got = triangular_lr(np.arange(12), 1.0, 9.0, 2, shrink=0.5)
    assert np.allclose(got, [1, 5, 9, 5, 1, 3, 5, 3, 1, 2, 3, 2])


def test_the_formula_of_the_paper_gives_the_same():
    for it in (0, 7, 999, 2000, 3999, 4000, 4001, 25_123):
        cycle = math.floor(1 + it / 4000)
        x = abs(it / 2000 - 2 * cycle + 1)
        assert np.isclose(
            triangular_lr(it, 0.001, 0.006, 2000), 0.001 + 0.005 * max(0, 1 - x)
        )
        assert np.isclose(
            triangular_lr(it, 0.001, 0.006, 2000, 0.5),
            0.001 + 0.005 * max(0, 1 - x) / 2 ** (cycle - 1),
        )


def test_the_shortest_cycle_jumps_between_two_rates():
    assert np.allclose(
        triangular_lr(np.arange(5), 0.1, 0.4, 1), [0.1, 0.4, 0.1, 0.4, 0.1]
    )


def test_an_array_of_any_shape_keeps_its_shape():
    it = np.array([[0, 5, 10], [15, 20, 25]])
    got = triangular_lr(it, 0.0, 1.0, 10)
    assert got.shape == (2, 3) and np.allclose(got, [[0, 0.5, 1], [0.5, 0, 0.5]])
    assert np.array_equal(it, [[0, 5, 10], [15, 20, 25]])


def test_the_rate_stays_between_its_bounds():
    got = triangular_lr(np.arange(100_000), 0.003, 0.02, 37, 0.9)
    assert got.min() == 0.003 and np.isclose(got.max(), 0.02) and np.argmax(got) == 37


def test_a_rate_that_falls_below_the_base():
    # Some let the momentum run the other way round, from high to low.
    assert np.allclose(
        triangular_lr(np.arange(5), 0.95, 0.85, 2), [0.95, 0.9, 0.85, 0.9, 0.95]
    )
