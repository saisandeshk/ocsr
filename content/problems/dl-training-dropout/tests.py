import numpy as np

from _load import load_solution

_module = load_solution(__file__)
dropout_mask, dropout_forward, dropout_backward = (
    _module.dropout_mask,
    _module.dropout_forward,
    _module.dropout_backward,
)


def test_what_is_kept_is_scaled_up():
    x = np.array([[4.0, 8.0, 12.0], [-4.0, 0.0, 1.0]])
    mask = np.array([[True, False, True], [True, True, False]])
    assert np.allclose(dropout_forward(x, mask, p=0.2), [[5, 0, 15], [-5, 0, 0]])


def test_gradients_pass_where_the_input_was_kept():
    got = dropout_backward(
        np.array([1.0, 2.0, -3.0]), np.array([True, False, True]), p=0.25
    )
    assert np.allclose(got, [4 / 3, 0, -4])


def test_a_mask_of_numbers_works_too():
    mask = np.array([1.0, 0.0])
    assert np.allclose(dropout_forward(np.array([3.0, 3.0]), mask, p=0.5), [6, 0])
    assert np.allclose(dropout_backward(np.array([3.0, 3.0]), mask, p=0.5), [6, 0])


def test_the_mask_drops_with_probability_p():
    # Of 100,000 draws with p = 0.2, the share that is kept lies within
    # 0.8 +- 0.005 (four standard deviations).
    mask = dropout_mask(np.random.default_rng(0), (400, 250), 0.2)
    assert mask.shape == (400, 250)
    assert mask.dtype == bool
    assert abs(mask.mean() - 0.8) < 0.005


def test_every_element_is_drawn_on_its_own():
    # If whole rows or columns were dropped together, their shares would be 0 or 1.
    mask = dropout_mask(np.random.default_rng(1), (400, 250), 0.5)
    for axis in (0, 1):
        share = mask.mean(axis=axis)
        assert 0.3 < share.min() and share.max() < 0.7


def test_two_masks_differ_and_a_seed_repeats_them():
    rng = np.random.default_rng(2)
    first, second = dropout_mask(rng, 50, 0.5), dropout_mask(rng, 50, 0.5)
    assert not np.array_equal(first, second)
    assert np.array_equal(first, dropout_mask(np.random.default_rng(2), 50, 0.5))


def test_with_p_zero_everything_passes():
    mask = dropout_mask(np.random.default_rng(3), (100, 100), 0.0)
    assert mask.all()
    x = np.arange(4.0)
    assert np.array_equal(dropout_forward(x, np.ones(4, dtype=bool), 0.0), x)


def test_on_average_nothing_changes():
    rng = np.random.default_rng(4)
    x = np.array([1.0, -2.0, 4.0])
    x_many = np.tile(x, (50_000, 1))
    got = dropout_forward(x_many, dropout_mask(rng, x_many.shape, 0.3), 0.3).mean(
        axis=0
    )
    assert np.allclose(got, x, rtol=0.02)


def test_float32_stays_float32():
    x = np.ones((3, 4), dtype=np.float32)
    mask = dropout_mask(np.random.default_rng(5), x.shape, 0.5)
    assert dropout_forward(x, mask, 0.5).dtype == np.float32
    assert dropout_backward(x, mask, 0.5).dtype == np.float32


def test_the_arrays_stay_as_they_were():
    x, mask = np.array([1.0, 2.0]), np.array([True, False])
    dropout_forward(x, mask, 0.5)
    dropout_backward(x, mask, 0.5)
    assert np.array_equal(x, [1, 2])
    assert np.array_equal(mask, [True, False])
