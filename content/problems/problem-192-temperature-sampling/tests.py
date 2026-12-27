import numpy as np

from _load import load_solution

solve = load_solution(__file__).solve


def quietly(logits, temperature):
    """An overflow or a division by zero is an error here, not a warning."""
    with np.errstate(over="raise", divide="raise", invalid="raise"):
        return np.asarray(solve(logits, temperature))


def test_at_temperature_1_it_is_softmax():
    # e / (1 + e) = 0.7310585786
    assert np.allclose(solve([1.0, 2.0], 1.0), [0.2689414214, 0.7310585786])


def test_a_temperature_of_one_half_squares_the_odds():
    z = np.log([3.0, 1.0, 2.0])  # the odds at temperature 1 are 3 : 1 : 2
    assert np.allclose(solve(z, 0.5), np.array([9.0, 1.0, 4.0]) / 14)


def test_a_temperature_of_2_takes_the_root_of_the_odds():
    z = np.log([9.0, 1.0, 4.0])
    assert np.allclose(solve(z, 2.0), np.array([3.0, 1.0, 2.0]) / 6)


def test_equal_scores_share_at_every_temperature():
    for t in (0.1, 1.0, 50.0):
        assert np.allclose(solve([4.0, 4.0, 4.0, 4.0], t), 0.25)


def test_large_scores_do_not_overflow():
    assert np.allclose(quietly([1000.0, 1000.0, 0.0], 1.0), [0.5, 0.5, 0.0])
    assert np.allclose(quietly([-1000.0, -1001.0], 1.0), [0.7310585786, 0.2689414214])


def test_a_very_low_temperature_does_not_overflow():
    assert np.allclose(quietly([5.0, 7.0, 6.0], 0.001), [0.0, 1.0, 0.0])


def test_zero_gives_everything_to_the_first_of_the_largest():
    assert np.array_equal(quietly([1.0, 3.0, 3.0, 2.0], 0), [0.0, 1.0, 0.0, 0.0])
    assert np.array_equal(quietly([-2.0, -1.0], 0.0), [0.0, 1.0])


def test_whole_numbers_are_taken_too():
    whole = np.array([2, 1, 0])
    assert np.allclose(solve(whole, 0.5), solve([2.0, 1.0, 0.0], 0.5))
    assert np.array_equal(np.asarray(solve(whole, 0)), [1.0, 0.0, 0.0])


def test_the_logits_are_left_as_they_were():
    z = np.array([0.5, 2.0, -1.0])
    solve(z, 0.7)
    solve(z, 0)
    assert np.array_equal(z, [0.5, 2.0, -1.0])
