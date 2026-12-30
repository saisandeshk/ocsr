import pytest

from _load import load_solution

mod = load_solution(__file__)
fold, cost = mod.fold, mod.cost


def test_nothing_is_folded_if_it_fits():
    assert fold([100, 200], 300, 50) == 0 and fold([], 10, 5) == 0


def test_the_smallest_number_that_is_enough():
    assert (
        fold([100, 100, 100, 100], 350, 50) == 1
        and fold([100, 100, 100, 100], 349, 50) == 2
    )
    assert fold([10, 10, 500, 10], 100, 50) == 3


def test_a_summary_can_be_longer_than_what_it_replaces():
    # The first message alone wins nothing, since the summary is as long.
    assert fold([50, 50, 50, 50], 150, 50) == 2


def test_the_last_message_always_stays():
    with pytest.raises(ValueError):
        fold([10, 10, 100], 100, 20)
    assert fold([10, 10, 100], 118, 9) == 2
    with pytest.raises(ValueError):
        fold([500], 100, 20)


def test_without_folding_the_old_part_costs_a_tenth():
    total, folds = cost([100, 50, 10], high=1000, low=500, summary=20)
    assert total == pytest.approx(100 + (10 + 50) + (15 + 10)) and folds == 0


def test_a_talk_that_is_exactly_as_long_as_allowed_is_not_folded():
    total, folds = cost([55, 45], high=100, low=60, summary=20)
    assert total == pytest.approx(55 + 5.5 + 45) and folds == 0


def test_a_step_with_folding_costs_everything():
    # 300 tokens are too many. The summary, the second and the third are left
    # if low allows it.
    total, folds = cost([100, 100, 100], high=250, low=250, summary=50)
    assert total == pytest.approx(100 + 110 + 250) and folds == 1


def test_after_folding_the_cache_works_again():
    total, folds = cost([100, 100, 100, 40], high=250, low=150, summary=50)
    assert total == pytest.approx(100 + 110 + 150 + (15 + 40)) and folds == 1


def test_a_summary_is_folded_again():
    # Steps: 100, then 50 + 100, and each further one the same again.
    total, folds = cost([100] * 5, high=150, low=150, summary=50)
    assert total == pytest.approx(100 + 4 * 150) and folds == 4


def test_more_distance_costs_less():
    costs = [cost([100] * 300, 3000, low, 100) for low in (2900, 2000, 1000)]
    assert (
        costs[0][0] > costs[1][0] > costs[2][0]
        and costs[0][1] > 100 > costs[1][1] > costs[2][1]
    )


def test_the_list_that_is_passed_in_stays():
    sizes = [100, 100, 100]
    cost(sizes, 150, 150, 10)
    fold(sizes, 150, 10)
    assert sizes == [100, 100, 100] and cost([], 10, 5, 1) == (0, 0)
