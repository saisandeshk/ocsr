import numpy as np
import pytest

from _load import load_solution

omp = load_solution(__file__).omp


def atoms(rng, n, d):
    D = rng.normal(size=(n, d))
    return D / np.linalg.norm(D, axis=0)


def sparse(rng, d, k):
    x = np.zeros(d)
    x[rng.choice(d, size=k, replace=False)] = rng.uniform(1, 2, size=k) * rng.choice(
        [-1, 1], size=k
    )
    return x


def test_with_the_axes_as_atoms_the_largest_entries_stay():
    y = np.array([1.0, -7.0, 3.0, 0.5])
    assert np.allclose(omp(np.eye(4), y, 2), [0, -7, 3, 0])
    assert np.allclose(omp(np.eye(4), y, 4), y)


def test_no_atoms_give_zero():
    D = atoms(np.random.default_rng(0), 5, 9)
    assert (
        omp(D, D[:, 2], 0).tolist() == [0] * 9
        and omp(D, np.zeros(5), 3).tolist() == [0] * 9
    )


def test_all_coefficients_are_fitted_anew():
    # The atoms (1, 0) and (0.6, 0.8).
    # y = (1, 2) matches the second one better: 2.2 against 1.
    D, y = np.array([[1.0, 0.6], [0.0, 0.8]]), np.array([1.0, 2.0])
    assert np.allclose(omp(D, y, 1), [0, 2.2])
    # Both together are exact: 2.5 * (0.6, 0.8) - 0.5 * (1, 0).
    assert np.allclose(omp(D, y, 2), [-0.5, 2.5])


def test_a_few_numbers_are_found_among_many():
    rng = np.random.default_rng(1)
    for _ in range(20):
        D, x = atoms(rng, 60, 200), sparse(rng, 200, 4)
        assert np.allclose(omp(D, D @ x, 4), x)


def test_what_is_left_is_perpendicular_to_the_chosen_atoms():
    rng = np.random.default_rng(2)
    D, y = atoms(rng, 20, 50), rng.normal(size=20)
    lengths = [np.linalg.norm(y)]
    for k in (1, 3, 8):
        x = omp(D, y, k)
        rest = y - D @ x
        assert np.count_nonzero(x) == k and np.allclose(D[:, x != 0].T @ rest, 0)
        lengths.append(np.linalg.norm(rest))
    assert lengths == sorted(lengths, reverse=True)


def test_the_first_atom_is_the_one_with_the_best_match():
    rng = np.random.default_rng(3)
    for _ in range(10):
        D, y = atoms(rng, 6, 15), rng.normal(size=6)
        matches = [abs(sum(a * b for a, b in zip(D[:, j], y))) for j in range(15)]
        assert np.flatnonzero(omp(D, y, 1)).tolist() == [matches.index(max(matches))]


def test_it_stops_when_nothing_is_left():
    rng = np.random.default_rng(4)
    D, x = atoms(rng, 30, 40), np.zeros(40)
    x[[3, 17]] = [2.0, -1.0]
    got = omp(D, D @ x, 25)
    assert np.allclose(got, x) and np.count_nonzero(got) <= 4


def test_it_agrees_with_scikit_learn():
    linear_model = pytest.importorskip("sklearn.linear_model")
    rng = np.random.default_rng(5)
    D = atoms(rng, 25, 60)
    y = D @ sparse(rng, 60, 5) + 0.05 * rng.normal(size=25)
    assert np.allclose(
        omp(D, y, 6), linear_model.orthogonal_mp(D, y, n_nonzero_coefs=6)
    )


def test_the_measurements_stay_as_they_are():
    rng = np.random.default_rng(6)
    D, y = atoms(rng, 8, 12), rng.normal(size=8)
    copies = D.copy(), y.copy()
    omp(D, y, 3)
    assert np.array_equal(D, copies[0]) and np.array_equal(y, copies[1])
