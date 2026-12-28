import pytest
from _load import load_solution

_module = load_solution(__file__)
Server = _module.Server
step_seconds = _module.step_seconds
dollars_per_million = _module.dollars_per_million
cheapest = _module.cheapest

# Reads 10 bytes and does 1000 operations per second, for 3600 dollars an hour:
# a dollar per second.
TOY = Server("toy", 3600.0, 10.0, 1000.0)


def test_a_small_batch_waits_for_the_weights():
    # 40 bytes at 10 per second, against 3 * 50 operations at 1000 per second.
    assert step_seconds(TOY, 40, 50, 3) == pytest.approx(4.0)


def test_a_large_batch_waits_for_the_arithmetic():
    assert step_seconds(TOY, 40, 50, 200) == pytest.approx(10.0)


def test_a_token_pays_its_share_of_the_step():
    # 4 seconds for 4 dollars make 8 tokens.
    assert dollars_per_million(TOY, 40, 50, 8) == pytest.approx(0.5e6)


def test_the_price_halves_with_twice_the_batch_and_then_stays():
    prices = [dollars_per_million(TOY, 40, 50, b) for b in (20, 40, 80, 160, 1000)]
    assert prices[1] == pytest.approx(prices[0] / 2) and prices[2] == pytest.approx(
        prices[0] / 4
    )
    assert prices[3] == pytest.approx(prices[2]) and prices[4] == pytest.approx(
        prices[2]
    )


def test_a_large_model_on_eight_a100():
    # 70 billion weights of 2 bytes, 2 operations each.
    # One A100: 2.039 TB/s and 312 TFLOP/s.
    node = Server("8 x A100", 12.0, 8 * 2.039e12, 8 * 312e12)
    assert step_seconds(node, 140e9, 140e9, 1) == pytest.approx(8.583e-3, rel=1e-3)
    assert dollars_per_million(node, 140e9, 140e9, 1) == pytest.approx(28.61, rel=1e-3)
    assert dollars_per_million(node, 140e9, 140e9, 32) == pytest.approx(0.894, rel=1e-3)


def test_the_best_buy_changes_with_the_batch():
    wide = Server("much bandwidth", 5.0, 100.0, 1000.0)
    quick = Server("much arithmetic", 5.0, 50.0, 4000.0)
    names = [cheapest([wide, quick], 100, 10, b) for b in (1, 100, 199, 201, 5000)]
    assert names == ["much bandwidth"] * 3 + ["much arithmetic"] * 2


def test_the_cheapest_by_the_hour_is_not_the_cheapest_by_the_token():
    slow, fast = Server("slow", 1.0, 10.0, 1e6), Server("fast", 3.0, 50.0, 1e6)
    assert cheapest([slow, fast], 100, 1, 4) == "fast"


def test_of_equal_ones_the_first_in_the_list():
    a, b = Server("b first", 2.0, 10.0, 1e3), Server("a second", 4.0, 20.0, 1e3)
    assert cheapest([a, b], 100, 1, 2) == "b first"
    assert cheapest([b, a], 100, 1, 2) == "a second"
