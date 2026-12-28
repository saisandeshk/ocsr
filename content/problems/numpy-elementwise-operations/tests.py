import numpy as np

from _load import load_solution

_module = load_solution(__file__)
growth = _module.growth
drawdown = _module.drawdown

PRICES = np.array([100.0, 120.0, 90.0, 150.0, 120.0])


def test_the_change_from_day_to_day():
    assert np.allclose(growth(PRICES), [0.2, -0.25, 2 / 3, -0.2])


def test_growth_brings_the_prices_back():
    prices = np.random.default_rng(0).uniform(1, 9, size=50)
    assert np.allclose(prices[0] * np.cumprod(1 + growth(prices)), prices[1:])


def test_a_single_day_has_no_growth():
    assert growth(np.array([5.0])).shape == (0,) and np.array_equal(
        drawdown(np.array([5.0])), [0.0]
    )


def test_how_far_below_the_highest_so_far():
    assert np.allclose(drawdown(PRICES), [0, 0, -0.25, 0, -0.2])


def test_a_later_record_does_not_count_for_earlier_days():
    assert np.allclose(drawdown(np.array([2.0, 1.0, 100.0])), [0, -0.5, 0])


def test_prices_that_only_rise_or_only_fall():
    assert np.allclose(drawdown(np.arange(1.0, 9.0)), 0)
    assert np.allclose(drawdown(np.array([8.0, 4.0, 2.0])), [0, -0.5, -0.75])


def test_whole_numbers_are_not_cut_off():
    assert np.allclose(growth(np.array([2, 3, 2])), [0.5, -1 / 3])
    assert np.allclose(drawdown(np.array([2, 3, 2])), [0, 0, -1 / 3])


def test_a_million_days_need_no_loop():
    import time

    prices = np.random.default_rng(1).uniform(1, 2, size=1_000_000)
    start = time.thread_time()
    growth(prices)
    drawdown(prices)
    assert time.thread_time() - start < 0.5


def test_the_prices_are_left_as_they_were():
    prices = PRICES.copy()
    growth(prices)
    drawdown(prices)
    assert np.array_equal(prices, PRICES)
