import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
objective, ista, fista = mod.objective, mod.ista, mod.fista


def blurred(seed, n=40):
    rng = np.random.default_rng(seed)
    t = np.arange(n)
    D = np.exp(-((t[:, None] - t) ** 2) / 4)
    x = np.zeros(n)
    x[[8, 15, 30]] = [2.0, -1.0, 1.5]
    return D, D @ x + 0.01 * rng.normal(size=n), x


def test_the_value_of_the_objective():
    D, y, x = (
        np.array([[1.0, 2.0], [0.0, 1.0]]),
        np.array([1.0, 1.0]),
        np.array([1.0, -2.0]),
    )
    got = objective(D, y, x, 0.5)  # the rest is (4, 3)
    assert got == pytest.approx(12.5 + 1.5) and type(got) is float


def test_no_steps_give_zero():
    D, y, _ = blurred(0)
    assert not ista(D, y, 0.1, 0).any() and not fista(D, y, 0.1, 0).any()


def test_with_the_axes_as_atoms_one_step_is_enough():
    y = np.array([3.0, -0.2, -2.0])
    for way in (ista, fista):
        assert np.allclose(way(np.eye(3), y, 0.5, 1), [2.5, 0, -1.5])
        assert np.allclose(way(np.eye(3), y, 0.5, 9), [2.5, 0, -1.5])


def test_two_rounds_of_ista_by_hand():
    # One atom of length 2, so L = 4.
    # y = (4, 0): from 0 the gradient is -8, x = 2 - 1 / 4.
    D = np.array([[2.0, 0.0], [0.0, 1.0]])
    x1 = np.array([8 / 4 - 1 / 4, 4 / 4 - 1 / 4])
    y = np.array([4.0, 4.0])
    assert np.allclose(ista(D, y, 1.0, 1), x1)
    # The second entry goes on: x + (4 - x) / 4 - 1 / 4.
    assert np.allclose(ista(D, y, 1.0, 2), [1.75, 0.75 + 3.25 / 4 - 0.25])


def test_more_measurements_than_atoms():
    # The numbers of the test above, with a row that no atom reaches.
    D, y = np.array([[2.0, 0.0], [0.0, 0.0], [0.0, 1.0]]), np.array([4.0, 9.0, 4.0])
    for way in (ista, fista):
        assert np.allclose(way(D, y, 1.0, 2), [1.75, 0.75 + 3.25 / 4 - 0.25])


def test_the_third_round_of_fista_starts_beyond_the_second():
    D, y = np.array([[2.0, 0.0], [0.0, 1.0]]), np.array([4.0, 4.0])
    step = lambda v: v + (4 - v) / 4 - 0.25  # for the second entry
    s2 = (1 + np.sqrt(5)) / 2
    s3 = (1 + np.sqrt(1 + 4 * s2**2)) / 2
    x1 = step(0.0)
    x2 = step(x1)  # (s - 1) is 0 in the first round
    x3 = step(x2 + (s2 - 1) / s3 * (x2 - x1))
    assert np.allclose(fista(D, y, 1.0, 2)[1], x2) and np.allclose(
        fista(D, y, 1.0, 3)[1], x3
    )


def test_ista_never_goes_uphill():
    D, y, _ = blurred(1)
    values = [objective(D, y, ista(D, y, 0.05, steps), 0.05) for steps in range(0, 40)]
    assert all(b <= a + 1e-12 for a, b in zip(values, values[1:]))


def test_fista_is_far_ahead_after_the_same_number_of_rounds():
    D, y, _ = blurred(2)
    best = objective(D, y, fista(D, y, 0.05, 5000), 0.05)
    slow, fast = (
        objective(D, y, way(D, y, 0.05, 300), 0.05) - best for way in (ista, fista)
    )
    assert 0 <= fast < slow / 5


def test_the_stars_are_found_and_the_rest_is_zero():
    D, y, x = blurred(3)
    got = fista(D, y, 0.05, 4000)
    assert (
        set(np.flatnonzero(np.abs(got) > 0.2)) == {8, 15, 30}
        and np.count_nonzero(got) < 12
    )
    assert np.allclose(got[[8, 15, 30]], x[[8, 15, 30]], atol=0.15)


def test_at_the_end_no_entry_wants_to_move():
    D, y, _ = blurred(4)
    lam = 0.05
    x = fista(D, y, lam, 5000)
    pull = D.T @ (y - D @ x)
    assert np.abs(pull).max() <= lam + 1e-6 and np.allclose(
        pull[x != 0], lam * np.sign(x[x != 0]), atol=1e-6
    )
