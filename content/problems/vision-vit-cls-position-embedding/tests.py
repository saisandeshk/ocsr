import numpy as np
from solution import resize, stretch_positions

rng = np.random.default_rng(0)


def test_twice_as_many_places_lie_a_quarter_beside_the_old_ones():
    # The middles of the new places are at -0.25, 0.25, 0.75 and 1.25 of the old ones
    grid = np.array([0.0, 4.0]).reshape(2, 1, 1)
    np.testing.assert_allclose(resize(grid, 4, 1).ravel(), [0, 1, 3, 4])


def test_the_same_size_changes_nothing():
    grid = rng.normal(size=(3, 5, 2))
    np.testing.assert_allclose(resize(grid, 3, 5), grid)


def test_shrinking_to_half_takes_the_middle_of_two():
    grid = np.array([0.0, 2.0, 10.0, 20.0]).reshape(1, 4, 1)
    np.testing.assert_allclose(resize(grid, 1, 2).ravel(), [1, 15])


def test_a_flat_grid_stays_flat():
    grid = np.broadcast_to(np.array([1.0, -2.0]), (4, 3, 2))
    np.testing.assert_allclose(
        resize(grid, 7, 2), np.broadcast_to([1.0, -2.0], (7, 2, 2))
    )


def test_a_slope_stays_a_slope_away_from_the_border():
    rows, columns = np.meshgrid(np.arange(6.0), np.arange(8.0), indexing="ij")
    grid = np.stack([rows + 10 * columns, rows], axis=-1)
    new = resize(grid, 12, 24)
    y, x = (np.arange(12) + 0.5) / 2 - 0.5, (np.arange(24) + 0.5) / 3 - 0.5
    want = y[1:-1, None] + 10 * x[None, 1:-1]
    np.testing.assert_allclose(new[1:-1, 1:-1, 0], want, atol=1e-12)


def test_rows_and_columns_are_not_mixed_up():
    grid = np.array([[0.0, 1.0, 2.0], [10.0, 11.0, 12.0]])[..., None]
    new = resize(grid, 2, 6)[..., 0]
    assert new.shape == (2, 6)
    np.testing.assert_allclose(new[1] - new[0], 10)
    np.testing.assert_allclose(new[0], [0, 0.25, 0.75, 1.25, 1.75, 2])


def test_a_single_place_is_copied_everywhere():
    new = resize(np.array([[[3.0, 4.0]]]), 3, 2)
    np.testing.assert_allclose(new, np.broadcast_to([3.0, 4.0], (3, 2, 2)))


def test_the_extra_token_stays_in_front_and_out_of_the_mix():
    positions = np.concatenate([np.full((1, 2), 1000.0), rng.normal(size=(12, 2))])
    larger = stretch_positions(positions, (3, 4), (6, 5))
    assert larger.shape == (31, 2)
    np.testing.assert_array_equal(larger[0], [1000, 1000])
    np.testing.assert_allclose(
        larger[1:].reshape(6, 5, 2), resize(positions[1:].reshape(3, 4, 2), 6, 5)
    )


def test_the_old_positions_are_not_changed():
    positions = rng.normal(size=(5, 3))
    before = positions.copy()
    stretch_positions(positions, (2, 2), (4, 4))
    np.testing.assert_array_equal(positions, before)
