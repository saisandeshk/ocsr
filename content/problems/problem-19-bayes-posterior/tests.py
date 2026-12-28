import pytest

from _load import load_solution

_module = load_solution(__file__)
posterior = _module.posterior
positives_needed = _module.positives_needed


def by_products(prior, hit, false_alarm, results):
    ill, healthy = prior, 1 - prior
    for positive in results:
        ill *= hit if positive else 1 - hit
        healthy *= false_alarm if positive else 1 - false_alarm
    return ill / (ill + healthy)


def test_without_a_result_nothing_changes():
    got = posterior(0.3, 0.9, 0.2, [])
    assert got == pytest.approx(0.3) and isinstance(got, float)


def test_one_positive_result_counted_in_people():
    # Of 1000 people, 200 are ill and 160 of them are found.
    # Of the 800 healthy ones, 80 get a false alarm.
    assert posterior(0.2, 0.8, 0.1, [True]) == pytest.approx(160 / 240)


def test_one_negative_result_counted_in_people():
    assert posterior(0.2, 0.8, 0.1, [False]) == pytest.approx(40 / 760)


def test_mixed_results_agree_with_the_products():
    for results in (
        [True, True],
        [True, False],
        [False, True, True, False],
        [True] * 6 + [False] * 3,
    ):
        want = by_products(0.03, 0.7, 0.25, results)
        assert posterior(0.03, 0.7, 0.25, results) == pytest.approx(want), results


def test_the_order_of_the_results_plays_no_part():
    a = posterior(0.1, 0.8, 0.3, [True, True, False])
    assert a == pytest.approx(posterior(0.1, 0.8, 0.3, [False, True, True]))


def test_thousands_of_results():
    # A positive and a negative one cancel here.
    assert posterior(0.25, 0.6, 0.4, [True, False] * 3000) == pytest.approx(0.25)
    assert posterior(0.25, 0.9, 0.1, [True] * 5000) == pytest.approx(1)
    assert posterior(0.25, 0.9, 0.1, [False] * 5000) == pytest.approx(0)


def test_the_smallest_number_of_positives():
    for prior, hit, false_alarm, sure in (
        (0.001, 0.99, 0.02, 0.99),
        (0.01, 0.7, 0.5, 0.95),
        (0.4, 0.9, 0.1, 0.5),
    ):
        m = positives_needed(prior, hit, false_alarm, sure)
        assert isinstance(m, int)
        assert by_products(prior, hit, false_alarm, [True] * m) >= sure, prior
        assert by_products(prior, hit, false_alarm, [True] * (m - 1)) < sure, prior


def test_nothing_is_needed_if_one_is_sure_already():
    assert (
        positives_needed(0.8, 0.9, 0.1, 0.7) == 0
        and positives_needed(0.999, 0.6, 0.5, 0.2) == 0
    )
