import pytest
from solution import best_buy, elementwise, product, seconds


def test_a_product_moves_three_matrices():
    assert product(2, 3, 5, 4) == (60, (6 + 15 + 10) * 4)


def test_a_function_reads_its_inputs_and_writes_one_result():
    assert elementwise(100, 1, 2) == (100, 400)
    assert elementwise(100, 3, 2) == (100, 800)


def test_the_slower_of_two_things_decides():
    assert seconds([(100, 10)], (10, 10)) == pytest.approx(10)
    assert seconds([(100, 10)], (1000, 1)) == pytest.approx(10)


def test_every_layer_waits_for_its_own_reason():
    # 5 and 7 seconds. All together, it would look like max(6, 8).
    assert seconds([(5, 1), (1, 7)], (1, 1)) == pytest.approx(12)
    assert seconds([(5, 1), (1, 7)], (2, 2)) == pytest.approx(2.5 + 3.5)


def test_faster_arithmetic_does_not_help_a_layer_that_waits_for_memory():
    layers = [(1, 100)]
    offers = {"arithmetic": (50, 1), "memory": (1, 2)}
    assert best_buy(layers, (1, 1), offers) == ("memory", pytest.approx(2.0))


def test_the_speed_up_is_that_of_the_whole_network():
    # 10 + 10 before. With twice the arithmetic: 5 + 10.
    layers = [(10, 1), (1, 10)]
    name, speedup = best_buy(layers, (1, 1), {"arithmetic": (2, 1)})
    assert name == "arithmetic" and speedup == pytest.approx(20 / 15)


def test_a_worse_offer_can_be_the_best_of_all():
    name, speedup = best_buy([(10, 1)], (10, 10), {"old": (1, 10), "older": (0.5, 10)})
    assert name == "old" and speedup == pytest.approx(0.1)


def test_equal_offers_give_the_first():
    assert best_buy([(1, 10)], (1, 1), {"b": (2, 5), "a": (9, 5)})[0] == "b"
