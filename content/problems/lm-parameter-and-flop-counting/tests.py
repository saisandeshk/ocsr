import pytest
from solution import attention_share, days, training_operations


def test_a_token_costs_six_for_each_weight_and_the_comparisons():
    assert training_operations(1000, 2, 10, 5, 1) == pytest.approx(
        6000 + 12 * 2 * 10 * 5
    )


def test_every_token_costs_the_same():
    one = training_operations(1e6, 4, 64, 128, 1)
    assert training_operations(1e6, 4, 64, 128, 5e9) == pytest.approx(5e9 * one)


def test_the_published_number_for_a_known_model():
    # 3.14e23 without the comparisons
    total = training_operations(174.6e9, 96, 12288, 2048, 300e9)
    assert 3.14e23 < total < 3.3e23


def test_a_day_on_one_card():
    assert days(86_400 * 1e12, cards=1, peak=1e12, share=1.0) == pytest.approx(1.0)


def test_cards_and_their_share_divide_the_time():
    assert days(86_400 * 1e15, cards=100, peak=1e13, share=0.25) == pytest.approx(4.0)


def test_parts_of_a_second_count():
    assert days(1.5, cards=1, peak=1.0, share=1.0) == pytest.approx(1.5 / 86_400)


def test_the_share_of_the_comparisons():
    assert attention_share(200, 1, 10, 10) == pytest.approx(0.5)
    assert attention_share(200, 1, 10, 30) == pytest.approx(0.75)


def test_longer_texts_move_the_work_into_attention():
    shares = [attention_share(1e9, 24, 2048, T) for T in (512, 4096, 32768, 262144)]
    assert shares == sorted(shares)
    assert shares[0] < 0.1 and shares[-1] > 0.9


def test_all_results_are_floats():
    assert type(training_operations(10, 1, 2, 3, 4)) is float
    assert type(days(10, 1, 2, 1)) is float
    assert type(attention_share(10, 1, 2, 3)) is float
