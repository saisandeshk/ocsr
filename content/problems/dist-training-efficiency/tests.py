import math

from _load import load_solution

mod = load_solution(__file__)
alone_share, step_time, fewest_cards = mod.alone_share, mod.step_time, mod.fewest_cards


def test_perfect_sharing_has_nothing_left_alone():
    assert (
        math.isclose(alone_share(80, 10, 8), 0, abs_tol=1e-12)
        and alone_share(80, 80, 8) == 1
    )


def test_the_share_from_two_measurements():
    # Half alone: 100 seconds become 50 + 50 / 5.
    assert math.isclose(alone_share(100, 60, 5), 0.5)


def test_the_time_of_a_step():
    assert step_time(100, 0.2, 1) == 100 and math.isclose(step_time(100, 0.2, 4), 40)
    assert math.isclose(step_time(100, 0.2, 10**9), 20, rel_tol=1e-6)


def test_the_two_belong_together():
    for share in (0.0, 0.03, 0.4, 1.0):
        for cards in (2, 7, 64):
            assert math.isclose(
                alone_share(12.5, step_time(12.5, share, cards), cards),
                share,
                abs_tol=1e-12,
            )


def test_the_fewest_cards_are_just_enough():
    for share, limit in ((0.1, 30), (0.05, 7), (0.2, 21), (0.0, 3)):
        n = fewest_cards(100, share, limit)
        assert step_time(100, share, n) <= limit + 1e-9 < step_time(100, share, n - 1)


def test_a_limit_that_no_number_of_cards_reaches():
    assert fewest_cards(100, 0.1, 10) is None and fewest_cards(100, 0.1, 5) is None
    assert fewest_cards(100, 0.1, 10.5) == 180


def test_one_card_can_be_enough():
    assert fewest_cards(100, 0.3, 100) == 1 and fewest_cards(100, 0.3, 250) == 1


def test_rounding_does_not_cost_a_card():
    # 0.1 + 0.9 / 3 = 0.4 of the time: exactly three cards,
    # whatever the last digits say.
    for one in (1.0, 0.7, 3.3, 100.0, 1e-3):
        assert fewest_cards(one, 0.1, one * 0.4) == 3
        assert fewest_cards(one, 0.0, one / 7) == 7
    # Close to the time that no number of cards gets below, small errors grow.
    for cards in (1000, 20_000):
        assert fewest_cards(80, 0.7, step_time(80, 0.7, cards)) == cards
