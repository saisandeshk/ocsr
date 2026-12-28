import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
active_tiles, update = mod.active_tiles, mod.update

LOW, HIGH = np.array([0.0]), np.array([1.0])


def test_one_grid_on_a_line():
    for x, want in ((0.0, 0), (0.2, 0), (0.25, 1), (0.6, 2), (0.9, 3)):
        tiles = active_tiles(np.array([x]), LOW, HIGH, 4, 1)
        assert (
            tiles.shape == (1,)
            and np.issubdtype(tiles.dtype, np.integer)
            and tiles[0] == want
        )


def test_the_grids_are_shifted_one_after_the_other():
    # z = 4 * 0.4 = 1.6. With the shifts 0, 1/4, 2/4, 3/4: 1.6, 1.85, 2.1, 2.35.
    # A grid has five tiles.
    np.testing.assert_array_equal(
        active_tiles(np.array([0.4]), LOW, HIGH, 4, 4), [1, 5 + 1, 10 + 2, 15 + 2]
    )


def test_two_numbers_with_other_ranges():
    # z = 3 * (-1 + 4) / 6 = 1.5 and 3 * (25 - 10) / 20 = 2.25.
    # With the shift 1/2: 2.0 and 2.75. A grid has 4 x 4 tiles.
    tiles = active_tiles(
        np.array([-1.0, 25.0]), np.array([-4.0, 10.0]), np.array([2.0, 30.0]), 3, 2
    )
    np.testing.assert_array_equal(tiles, [1 * 4 + 2, 16 + 2 * 4 + 2])


def test_three_numbers_give_a_number_for_each_tile():
    n, T, seen = 2, 2, set()
    corners = np.array([0.1, 0.4, 0.6, 0.9])
    for x in np.stack(np.meshgrid(corners, corners, corners), -1).reshape(-1, 3):
        tiles = active_tiles(x, np.zeros(3), np.ones(3), n, T)
        want = []
        for k in range(T):
            c = [int(np.floor(n * v + k / T)) for v in x]
            want.append(k * 27 + c[0] * 9 + c[1] * 3 + c[2])
        assert tiles.tolist() == want
        seen.update(want)
    assert max(seen) < T * 27


def test_the_ends_and_what_lies_outside():
    top = active_tiles(np.array([1.0]), LOW, HIGH, 4, 4)
    np.testing.assert_array_equal(top, [4, 9, 14, 19])
    np.testing.assert_array_equal(active_tiles(np.array([7.0]), LOW, HIGH, 4, 4), top)
    np.testing.assert_array_equal(
        active_tiles(np.array([-7.0]), LOW, HIGH, 4, 4), [0, 5, 10, 15]
    )


def test_one_update_by_hand():
    w = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    guess = update(w, np.array([1, 4]), 11.0, 0.5)
    # The guess was 7. Half of the way to 11 is 2, so each of the two tiles gets 1.
    assert guess == pytest.approx(7) and type(guess) is float
    np.testing.assert_allclose(w, [1, 3, 3, 4, 6])


def test_a_whole_step_lands_on_the_target():
    w = np.random.default_rng(0).normal(size=8 * 6)
    tiles = active_tiles(np.array([0.37]), LOW, HIGH, 5, 8)
    update(w, tiles, -3.0, 1.0)
    assert w[tiles].sum() == pytest.approx(-3.0)


def test_neighbors_share_as_much_as_they_are_near():
    here = set(active_tiles(np.array([0.5]), LOW, HIGH, 4, 8).tolist())
    for steps, shared in ((0, 8), (1, 7), (3, 5), (7, 1), (8, 0), (12, 0)):
        for side in (-1, 1):
            there = active_tiles(np.array([0.5 + side * steps / 32]), LOW, HIGH, 4, 8)
            assert len(here & set(there.tolist())) == shared


def test_a_curve_is_learned_more_finely_than_one_grid_can():
    rng = np.random.default_rng(1)
    xs = rng.random(4000)
    check = np.linspace(0.02, 0.98, 60)
    off = []
    for T in (1, 8):
        w = np.zeros(T * 6)
        for x in xs:
            update(
                w,
                active_tiles(np.array([x]), LOW, HIGH, 5, T),
                float(np.sin(2 * np.pi * x)),
                0.1,
            )
        guess = np.array(
            [w[active_tiles(np.array([x]), LOW, HIGH, 5, T)].sum() for x in check]
        )
        off.append(np.sqrt(np.mean((guess - np.sin(2 * np.pi * check)) ** 2)))
    assert off[1] < off[0] / 2


def test_the_state_is_not_changed():
    state = np.array([5.0, -5.0])
    active_tiles(state, np.zeros(2), np.ones(2), 3, 2)
    np.testing.assert_array_equal(state, [5, -5])
