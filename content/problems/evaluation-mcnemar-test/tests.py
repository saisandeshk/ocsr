import numpy as np

from _load import load_solution

mcnemar_statistic = load_solution(__file__).mcnemar_statistic


def answers(only_a, only_b, both=5, neither=3):
    """The truth and two models that differ in this way, in a random order."""
    truth = np.zeros(only_a + only_b + both + neither, dtype=int)
    a = np.repeat([0, 1, 0, 1], [only_a, only_b, both, neither])
    b = np.repeat([1, 0, 0, 1], [only_a, only_b, both, neither])
    order = np.random.default_rng(0).permutation(len(truth))
    return truth, a[order], b[order]


def test_ten_against_three():
    assert np.isclose(mcnemar_statistic(*answers(10, 3)), 36 / 13)


def test_it_does_not_matter_which_model_comes_first():
    truth, a, b = answers(10, 3)
    assert np.isclose(mcnemar_statistic(truth, a, b), mcnemar_statistic(truth, b, a))


def test_cases_on_which_both_agree_do_not_count():
    assert mcnemar_statistic(*answers(9, 2, both=0, neither=0)) == mcnemar_statistic(
        *answers(9, 2, 500, 80)
    )


def test_an_even_division_gives_0():
    assert mcnemar_statistic(*answers(6, 6)) == 0.0


def test_a_lead_of_one_gives_0():
    assert mcnemar_statistic(*answers(7, 6)) == 0.0


def test_two_models_that_never_differ():
    truth = np.array([0, 1, 1])
    with np.errstate(all="raise"):
        assert mcnemar_statistic(truth, truth, truth) == 0.0


def test_both_wrong_in_different_ways_is_no_difference():
    truth = np.array([0, 0, 0, 0])
    assert (
        mcnemar_statistic(truth, np.array([1, 1, 2, 0]), np.array([2, 2, 1, 0])) == 0.0
    )


def test_the_same_lead_weighs_less_among_many_differences():
    few, many = mcnemar_statistic(*answers(5, 0)), mcnemar_statistic(*answers(20, 15))
    assert np.isclose(few, 16 / 5) and np.isclose(many, 16 / 35)


def test_equal_models_are_rarely_above_the_limit():
    rng = np.random.default_rng(1)
    truth = np.ones(400, dtype=int)
    a, b = (
        (rng.random((2000, 400)) < 0.8).astype(int),
        (rng.random((2000, 400)) < 0.8).astype(int),
    )
    above = np.mean([mcnemar_statistic(truth, x, y) > 3.84 for x, y in zip(a, b)])
    assert 0.02 < above < 0.06


def test_the_result_is_a_float():
    assert type(mcnemar_statistic(*answers(4, 1))) is float
    assert type(mcnemar_statistic(*answers(0, 0))) is float
