import numpy as np

from _load import load_solution

_module = load_solution(__file__)
expected = _module.expected
chi_square = _module.chi_square


def test_a_small_table_by_hand():
    counts = np.array([[8, 2], [4, 6]])
    assert np.allclose(expected(counts), [[6, 4], [6, 4]])
    value, free = chi_square(counts)
    # 4/6 + 4/4 + 4/6 + 4/4
    assert (
        np.isclose(value, 10 / 3)
        and free == 1
        and isinstance(value, float)
        and isinstance(free, int)
    )


def test_rows_with_the_same_shares_are_independent():
    counts = np.array([[1, 2, 3], [10, 20, 30]])
    assert np.allclose(expected(counts), counts)
    assert np.allclose(chi_square(counts), [0, 2])


def test_the_margins_stay_the_same():
    counts = np.random.default_rng(0).integers(1, 50, size=(3, 5))
    e = expected(counts)
    assert e.shape == (3, 5)
    assert np.allclose(e.sum(axis=0), counts.sum(axis=0)) and np.allclose(
        e.sum(axis=1), counts.sum(axis=1)
    )


def test_agrees_with_loops_over_all_cells():
    counts = np.random.default_rng(1).integers(0, 40, size=(4, 3)) + 1
    want = 0.0
    for i in range(4):
        for j in range(3):
            e = counts[i].sum() * counts[:, j].sum() / counts.sum()
            want += (counts[i, j] - e) ** 2 / e
    value, free = chi_square(counts)
    assert np.isclose(value, want) and free == 6


def test_a_count_of_zero_is_no_problem():
    # Everybody in the first row says yes, everybody in the second one says no.
    assert np.allclose(chi_square(np.array([[10, 0], [0, 10]])), [20, 1])


def test_more_people_are_stronger_evidence():
    counts = np.array([[30, 170], [20, 80]])
    assert np.isclose(chi_square(10 * counts)[0], 10 * chi_square(counts)[0])


def test_chance_alone_gives_about_the_second_number():
    rng = np.random.default_rng(2)
    p = np.outer([0.2, 0.5, 0.3], [0.1, 0.2, 0.3, 0.4]).ravel()
    values = [chi_square(rng.multinomial(400, p).reshape(3, 4))[0] for _ in range(500)]
    assert 5.4 < np.mean(values) < 6.6


def test_the_counts_stay_as_they_were():
    counts = np.array([[1, 2], [3, 4]])
    chi_square(counts)
    assert counts.tolist() == [[1, 2], [3, 4]]
