import numpy as np
from solution import each_looks_at_all, look_up

rng = np.random.default_rng(0)


def test_two_keys_with_known_weights():
    # The scores are ln 3 and 0
    keys, values = np.array([[np.log(3), 0.0], [0.0, 1.0]]), np.array([[4.0], [8.0]])
    answer, weights = look_up(np.array([1.0, 0.0]), keys, values)
    np.testing.assert_allclose(weights, [0.75, 0.25])
    np.testing.assert_allclose(answer, [5.0])


def test_without_any_sharpness_it_is_the_mean():
    values = rng.normal(size=(5, 3))
    answer, weights = look_up(
        rng.normal(size=2), rng.normal(size=(5, 2)), values, sharpness=0.0
    )
    np.testing.assert_allclose(weights, 0.2)
    np.testing.assert_allclose(answer, values.mean(axis=0))


def test_a_very_sharp_question_gets_the_best_value():
    keys = np.array([[1.0, 0.0], [0.0, 1.0], [0.6, 0.6]])
    values = np.array([[10.0], [20.0], [30.0]])
    answer, weights = look_up(np.array([1.0, 1.0]), keys, values, sharpness=10_000.0)
    np.testing.assert_allclose(weights, [0, 0, 1], atol=1e-12)
    np.testing.assert_allclose(answer, [30.0])


def test_equal_keys_share_the_weight():
    keys = np.array([[2.0], [-1.0], [2.0]])
    _, weights = look_up(np.array([50.0]), keys, np.eye(3), sharpness=100.0)
    np.testing.assert_allclose(weights, [0.5, 0, 0.5], atol=1e-12)


def test_keys_and_values_can_have_other_lengths():
    answer, weights = look_up(
        rng.normal(size=4), rng.normal(size=(6, 4)), rng.normal(size=(6, 2))
    )
    assert answer.shape == (2,) and weights.shape == (6,)
    np.testing.assert_allclose(weights.sum(), 1)


def test_every_word_asks_the_whole_text():
    x = rng.normal(size=(4, 3))
    for t, new in enumerate(each_looks_at_all(x)):
        w = np.exp([x[t] @ x[s] for s in range(4)])
        np.testing.assert_allclose(new, sum(w[s] * x[s] for s in range(4)) / w.sum())


def test_a_single_word_only_finds_itself():
    np.testing.assert_allclose(each_looks_at_all(np.array([[3.0, -1.0]])), [[3, -1]])


def test_what_is_passed_in_stays_as_it_was():
    x = rng.normal(size=(3, 2))
    before = x.copy()
    each_looks_at_all(x)
    look_up(x[0], x, x, 2.0)
    np.testing.assert_array_equal(x, before)
