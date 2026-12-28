import numpy as np

from _load import load_solution

_module = load_solution(__file__)
build_sliding_window_mask, reach = _module.build_sliding_window_mask, _module.reach
sliding_window_attention = _module.sliding_window_attention


def test_a_window_of_two():
    no = -np.inf
    want = [[0, no, no, no], [0, 0, no, no], [no, 0, 0, no], [no, no, 0, 0]]
    assert np.array_equal(build_sliding_window_mask(4, 2), want)


def test_a_window_of_one_sees_only_itself():
    assert np.array_equal(build_sliding_window_mask(3, 1) == 0, np.eye(3, dtype=bool))


def test_a_window_as_long_as_the_text_is_causal():
    causal = np.where(np.arange(5) <= np.arange(5)[:, None], 0, -np.inf)
    for window_size in (5, 6, 100):
        assert np.array_equal(build_sliding_window_mask(5, window_size), causal)


def test_every_late_position_sees_as_many():
    seen = (build_sliding_window_mask(20, 7) == 0).sum(axis=1)
    assert np.array_equal(seen, [1, 2, 3, 4, 5, 6] + [7] * 14)


def test_attention_stays_in_the_window():
    x = np.random.default_rng(0).normal(size=(2, 3, 8, 4))
    output, weights = sliding_window_attention(x, x, x, 3)
    assert output.shape == (2, 3, 8, 4)
    assert np.array_equal(
        weights > 0, np.broadcast_to(build_sliding_window_mask(8, 3) == 0, (2, 3, 8, 8))
    )
    assert np.allclose(weights.sum(axis=-1), 1)


def test_an_output_is_attention_over_its_window_alone():
    q, k, v = np.random.default_rng(1).normal(size=(3, 8, 4))
    output, _ = sliding_window_attention(q, k, v, 3)
    e = np.exp(k[4:7] @ q[6] / 2)
    assert np.allclose(output[6], e @ v[4:7] / e.sum())


def test_the_reach_by_hand():
    assert reach(3, 1) == 3
    assert reach(3, 2) == 5
    assert reach(5, 0) == 1
    assert reach(1, 10) == 1
    assert type(reach(3, 2)) is int


def test_the_reach_is_what_a_real_stack_sees():
    # Follow who sees whom through the layers.
    # The last word of a text of 30 is far enough from its start.
    for window_size, num_layers in ((2, 4), (3, 3), (5, 6)):
        one_layer = (build_sliding_window_mask(30, window_size) == 0).astype(int)
        seen = np.linalg.matrix_power(one_layer, num_layers)[-1] > 0
        assert seen.sum() == reach(window_size, num_layers)


def test_the_arrays_stay_as_they_were():
    x = np.random.default_rng(2).normal(size=(6, 4))
    before = x.copy()
    sliding_window_attention(x, x, x, 2)
    assert np.array_equal(x, before)
