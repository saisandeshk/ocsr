import numpy as np

from _load import load_solution

mod = load_solution(__file__)
encode, encode_training = mod.encode, mod.encode_training

CITY = np.array(["a", "b", "a", "a", "b", "c"])
Y = np.array([1.0, 0.0, 0.0, 1.0, 1.0, 1.0])


def test_the_mean_of_each_category():
    assert np.allclose(encode(CITY, Y, np.array(["a", "b", "c"]), 0), [2 / 3, 1 / 2, 1])


def test_average_rows_pull_toward_the_middle():
    # The mean of all is 2/3; with m = 3, "c" has (1 + 2) / 4 and "b" (1 + 2) / 5.
    assert np.allclose(encode(CITY, Y, np.array(["c", "b"]), 3), [3 / 4, 3 / 5])


def test_an_unknown_category_gets_the_mean_of_all():
    assert np.allclose(encode(CITY, Y, np.array(["z", "a"]), 0), [2 / 3, 2 / 3])


def test_training_rows_learn_from_the_other_folds():
    got = encode_training(CITY, Y, np.array([0, 0, 0, 1, 1, 1]), 0)
    # Fold 0 learns from rows 3, 4, 5, and fold 1 from rows 0, 1, 2, which know no "c".
    assert np.allclose(got, [1, 1, 1, 1 / 2, 0, 1 / 3])


def test_the_middle_is_learned_from_the_other_folds_too():
    got = encode_training(CITY, Y, np.array([0, 0, 0, 1, 1, 1]), 1.0)
    # Other mean for fold 0: 1. For fold 1: 1/3.
    assert np.allclose(got, [1, 1, 1, (1 + 1 / 3) / 3, (0 + 1 / 3) / 2, 1 / 3])


def test_the_own_answer_never_counts():
    rng = np.random.default_rng(0)
    c, y, fold = rng.integers(0, 6, 60), rng.random(60), rng.integers(0, 4, 60)
    before = encode_training(c, y, fold, 2.0)
    for i in range(0, 60, 7):
        other = y.copy()
        other[i] += 100
        assert np.isclose(encode_training(c, other, fold, 2.0)[i], before[i])


def test_folds_may_have_any_numbers_and_sizes():
    fold = np.array([7, 7, 3, 9, 3, 7])
    got = encode_training(CITY, Y, fold, 0)
    want = np.array([1 / 2, 1, 1, 1 / 2, 0, 2 / 3])
    assert np.allclose(got, want)


def test_a_column_of_chance_explains_nothing():
    rng = np.random.default_rng(1)
    c, y = rng.integers(0, 300, 900), rng.random(900)
    naive, clean = encode(c, y, c, 0), encode_training(c, y, np.arange(900) % 5, 0)
    assert np.corrcoef(naive, y)[0, 1] > 0.4 and abs(np.corrcoef(clean, y)[0, 1]) < 0.12


def test_nothing_that_was_passed_in_is_changed():
    c, y, fold = CITY.copy(), Y.copy(), np.array([0, 0, 0, 1, 1, 1])
    encode_training(c, y, fold, 1.0)
    assert (
        np.array_equal(c, CITY)
        and np.array_equal(y, Y)
        and fold.tolist() == [0, 0, 0, 1, 1, 1]
    )
