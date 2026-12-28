import numpy as np
from solution import read_place, speeds

TURN = 2 * np.pi


def test_the_first_hand_turns_by_one_and_the_others_slower():
    np.testing.assert_allclose(speeds(8), [1, 0.1, 0.01, 0.001])


def test_the_base_decides_how_slow_the_last_hand_is():
    np.testing.assert_allclose(speeds(4, base=100.0), [1, 0.1])
    np.testing.assert_allclose(speeds(64)[-1], 10000 ** (-62 / 64))


def test_exact_hands_give_the_place_back():
    for dim in (8, 16, 64):
        for place in (0, 1, 6, 7, 100, 2047, 5000):
            assert read_place(place * speeds(dim) % TURN, dim) == place


def test_hands_with_errors_give_the_same_place():
    rng = np.random.default_rng(0)
    for dim in (8, 10, 32, 128):
        last = int(0.9 * TURN / speeds(dim)[-1])
        for place in rng.integers(0, last, size=50):
            angles = (
                place * speeds(dim) + rng.uniform(-0.2, 0.2, size=dim // 2)
            ) % TURN
            assert read_place(angles, dim) == place


def test_errors_at_the_limit_in_opposite_directions():
    for place in (3, 777, 4999):
        for signs in ([1, -1, 1, -1], [-1, 1, -1, 1], [1, 1, -1, -1]):
            angles = (place * speeds(8) + 0.199 * np.array(signs)) % TURN
            assert read_place(angles, 8) == place


def test_a_hand_that_slipped_below_zero_is_understood():
    for place in (0, 1, 2):
        angles = (place * speeds(16) - 0.19) % TURN
        assert read_place(angles, 16) == place


def test_the_result_is_a_whole_number():
    assert type(read_place(5 * speeds(8), 8)) is int
