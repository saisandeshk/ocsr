import numpy as np

from _load import load_solution

apply_penalties = load_solution(__file__).apply_penalties

Z = np.array([2.0, -1.0, 0.5, 3.0])


def softmax(z):
    p = np.exp(z - np.max(z))
    return p / p.sum()


def test_a_positive_score_is_divided_and_a_negative_one_multiplied():
    assert np.allclose(apply_penalties(Z, [0, 1], rep=2.0), [1.0, -2.0, 0.5, 3.0])


def test_the_repetition_penalty_counts_once():
    assert np.allclose(
        apply_penalties(Z, [0, 0, 0, 1, 1], rep=2.0), [1.0, -2.0, 0.5, 3.0]
    )


def test_the_frequency_penalty_counts_each_time():
    assert np.allclose(
        apply_penalties(Z, [3, 0, 3, 3], freq=0.5), [1.5, -1.0, 0.5, 1.5]
    )


def test_the_presence_penalty_counts_once():
    assert np.allclose(
        apply_penalties(Z, [3, 3, 3, 1], pres=0.75), [2.0, -1.75, 0.5, 2.25]
    )


def test_the_factor_comes_before_what_is_taken_off():
    # 4 / 2 - (2 * 1.5 + 0.25) = -1.25. The other way round it would be 0.375.
    got = apply_penalties(np.array([4.0, 1.0]), [0, 0], rep=2.0, freq=1.5, pres=0.25)
    assert np.allclose(got, [-1.25, 1.0])


def test_no_penalty_ever_raises_a_score():
    rng = np.random.default_rng(3)
    z = rng.normal(size=40) * 4
    ids = rng.integers(0, 40, size=30).tolist()
    got = apply_penalties(z, ids, rep=1.3, freq=0.1, pres=0.2)
    written = np.isin(np.arange(40), ids)
    assert (got[written] < z[written]).all()
    assert np.array_equal(got[~written], z[~written])


def test_with_nothing_written_nothing_changes():
    assert np.array_equal(apply_penalties(Z, [], rep=2.0, freq=1.0, pres=1.0), Z)


def test_a_penalty_that_is_not_given_does_nothing():
    assert np.array_equal(apply_penalties(Z, [0, 1, 1, 3]), Z)


def test_the_last_token_of_the_vocabulary_counts_too():
    assert np.allclose(apply_penalties(Z, [3], freq=1.0), [2.0, -1.0, 0.5, 2.0])
    assert np.allclose(apply_penalties(Z, [0], freq=1.0), [1.0, -1.0, 0.5, 3.0])


def test_the_odds_fall_by_e_to_the_penalty():
    before, after = softmax(Z), softmax(apply_penalties(Z, [3, 3], freq=0.5, pres=0.25))
    assert np.isclose((after[3] / after[2]) / (before[3] / before[2]), np.exp(-1.25))


def test_whole_numbers_are_taken_too():
    whole = np.array([3, -3, 1])
    assert np.allclose(
        apply_penalties(whole, [0, 1], rep=2.0, pres=0.5), [1.0, -6.5, 1.0]
    )


def test_the_scores_are_left_as_they_were():
    z = Z.copy()
    apply_penalties(z, [0, 1, 1, 2], rep=1.5, freq=0.5, pres=0.5)
    assert np.array_equal(z, Z)
