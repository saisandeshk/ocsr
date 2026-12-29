import numpy as np

from _load import load_solution

mod = load_solution(__file__)
chances, best_rounds = mod.chances, mod.best_rounds


def turned(size, count, rounds):
    """The probability by the angle."""
    angle = np.arcsin(np.sqrt(count / size))
    return np.sin((2 * np.arange(rounds + 1) + 1) * angle) ** 2


def by_matrices(size, marked, rounds):
    """The same with the two steps as matrices."""
    sign = np.diag([-1.0 if x in marked else 1.0 for x in range(size)])
    mirror = 2 / size * np.ones((size, size)) - np.eye(size)
    state, found = np.ones(size) / np.sqrt(size), []
    for _ in range(rounds + 1):
        found.append(sum(state[x] ** 2 for x in marked))
        state = mirror @ (sign @ state)
    return found


def test_without_a_round_it_is_a_guess():
    got = chances(10, [3, 4], 0)
    assert np.shape(got) == (1,) and np.allclose(got, [0.2])


def test_one_of_four_is_certain_after_one_round():
    assert np.allclose(chances(4, [2], 3), [0.25, 1, 0.25, 0.25])


def test_sizes_that_are_no_power_of_two():
    for size, marked in ((3, [0]), (7, [6]), (11, [2, 5, 8])):
        assert np.allclose(chances(size, marked, 9), by_matrices(size, marked, 9))


def test_the_rounds_agree_with_the_angle():
    assert np.allclose(chances(1024, [700], 60), turned(1024, 1, 60))
    assert np.allclose(chances(500, [0, 77, 499], 40), turned(500, 3, 40))


def test_it_does_not_matter_which_box_it_is():
    assert np.allclose(chances(64, [0], 12), chances(64, [63], 12))


def test_the_best_number_of_rounds_for_small_sizes():
    assert [best_rounds(n, 1) for n in (4, 16, 64, 1024)] == [1, 3, 6, 25]


def test_the_best_number_is_the_first_peak():
    for size, count in ((50, 1), (200, 3), (1000, 7), (333, 100), (9, 4)):
        k = best_rounds(size, count)
        # One turn past the right angle, in rounds: up to there, nothing is better.
        until = int(np.pi / 2 / np.arcsin(np.sqrt(count / size)))
        assert k == np.argmax(turned(size, count, until)) and type(k) is int


def test_twice_as_many_rounds_lose_it_again():
    k = best_rounds(4096, 1)
    found = chances(4096, [1234], 2 * k)
    assert found[k] > 0.999 and found[2 * k] < 0.001


def test_a_very_large_search_is_only_computed():
    k = best_rounds(2**60, 1)
    assert abs(k / 2**30 - np.pi / 4) < 1e-6
