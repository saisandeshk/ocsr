import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
center_crop, up_step, output_size = mod.center_crop, mod.up_step, mod.output_size


def test_the_middle_is_cut_out():
    x = np.arange(2 * 5 * 6).reshape(2, 5, 6)
    assert np.array_equal(center_crop(x, 3, 2), x[:, 1:4, 2:4])
    assert np.array_equal(center_crop(x, 5, 6), x)


def test_an_odd_rest_goes_away_at_the_end():
    x = np.arange(20).reshape(1, 4, 5)
    assert np.array_equal(center_crop(x, 1, 2), [[[6, 7]]])
    assert np.array_equal(center_crop(x, 3, 4), x[:, :3, :4])


def test_the_bridge_comes_first():
    below, bridge = (
        np.array([[[1.0, 2.0]], [[3.0, 4.0]]]),
        np.arange(24.0).reshape(1, 4, 6) + 100,
    )
    out = up_step(below, bridge)
    assert out.shape == (3, 2, 4) and np.array_equal(out[0], bridge[0, 1:3, 1:5])
    assert np.array_equal(out[1], [[1, 1, 2, 2]] * 2) and np.array_equal(
        out[2], [[3, 3, 4, 4]] * 2
    )


def test_every_pixel_becomes_a_square():
    rng = np.random.default_rng(0)
    below, bridge = rng.normal(size=(3, 4, 5)), rng.normal(size=(2, 8, 10))
    out = up_step(below, bridge)
    assert out.shape == (5, 8, 10) and np.array_equal(out[:2], bridge)
    for i, j in np.ndindex(8, 10):
        assert np.array_equal(out[2:, i, j], below[:, i // 2, j // 2])


def test_the_sizes_of_the_original_network():
    assert output_size(572, 4) == 388 and output_size(188, 4) == 4
    assert output_size(10, 0) == 6
    # 16 -> 12 -> 6 -> 2 -> 4 -> 0 has nothing left, 20 -> 16 -> 8 -> 4 -> 8 -> 4 has.
    assert output_size(20, 1) == 4


def test_a_convolution_on_real_maps_gives_the_same_sizes():
    for n in (20, 24, 40):
        maps, side = np.zeros((1, n, n)), n
        maps = maps[:, 4:, 4:]
        maps = maps[:, ::2, ::2][:, 4:, 4:]
        joined = up_step(maps, np.zeros((1, side - 4, side - 4)))
        assert joined.shape[1] - 4 == output_size(n, 1)


def test_sizes_that_do_not_work_are_refused():
    for n, depth in ((573, 4), (570, 4), (16, 1), (4, 0), (3, 1), (100, 5)):
        with pytest.raises(ValueError):
            output_size(n, depth)


def test_the_maps_stay_as_they_were():
    below, bridge = np.ones((1, 2, 2)), np.ones((1, 6, 6))
    out = up_step(below, bridge)
    out[:] = 5
    assert np.all(below == 1) and np.all(bridge == 1)
