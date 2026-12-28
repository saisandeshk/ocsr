import numpy as np

from _load import load_solution

_module = load_solution(__file__)
scale_logits_before_softmax, effective_choices = (
    _module.scale_logits_before_softmax,
    _module.effective_choices,
)


def test_divided_by_the_root():
    assert np.allclose(
        scale_logits_before_softmax(np.array([[4.0, -2, 6]]), 16), [[1, -0.5, 1.5]]
    )


def test_equal_scores_are_no_idea_at_all():
    assert np.allclose(effective_choices(np.full((2, 7), 3.0)), [7, 7])


def test_a_half_and_two_quarters():
    # The entropy is 1/2 log 2 + 2 * 1/4 log 4 = 3/2 log 2, so the result is 2 ** 1.5.
    assert np.allclose(effective_choices(np.log([[0.5, 0.25, 0.25]])), [2**1.5])


def test_one_result_for_each_row():
    logits = np.log(
        [
            [[1.0, 1, 1, 1], [1, 1e-30, 1e-30, 1e-30]],
            [[1, 1, 1e-30, 1e-30], [1, 1, 1, 1e-30]],
        ]
    )
    got = effective_choices(logits)
    assert got.shape == (2, 2)
    assert np.allclose(got, [[4, 1], [2, 3]])


def test_a_constant_on_all_scores_changes_nothing():
    logits = np.random.default_rng(0).normal(size=(3, 10))
    assert np.allclose(effective_choices(logits + 5000), effective_choices(logits))
    assert np.allclose(effective_choices(logits - 5000), effective_choices(logits))


def test_a_model_that_is_certain():
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        assert np.allclose(effective_choices(np.array([[0.0, 3000, -3000]])), [1])


def test_forbidden_words_add_nothing():
    no = -np.inf
    with np.errstate(invalid="raise"):
        assert np.allclose(
            effective_choices(
                np.array([[no, 1, 1, no], [no, no, no, 2], [0, 0, 0, no]])
            ),
            [2, 1, 3],
        )


def test_the_width_no_longer_matters():
    # A fresh model with 5000 words.
    # With a spread of 1 it hesitates between 5000 / e ** 0.5 = 3033 of them.
    rng = np.random.default_rng(1)
    for d in (32, 128, 512):
        logits = rng.normal(size=(20, d)) @ rng.normal(size=(5000, d)).T
        assert np.isclose(
            effective_choices(scale_logits_before_softmax(logits, d)).mean(),
            3033,
            rtol=0.1,
        )
        assert effective_choices(logits).mean() < 100


def test_the_scores_stay_as_they_were():
    logits = np.random.default_rng(2).normal(size=(3, 5))
    before = logits.copy()
    scale_logits_before_softmax(logits, 9)
    effective_choices(logits)
    assert np.array_equal(logits, before)
