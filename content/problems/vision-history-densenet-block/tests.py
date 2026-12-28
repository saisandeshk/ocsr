import numpy as np

from _load import load_solution

mod = load_solution(__file__)
dense_block, weights = mod.dense_block, mod.weights


def some_kernels(C, growth, seed):
    rng, kernels = np.random.default_rng(seed), []
    for g in growth:
        kernels.append(rng.normal(size=(g, C, 3, 3)))
        C += g
    return kernels


def one_layer(maps, kernel):
    """The new maps, pixel by pixel."""
    C, H, W = maps.shape
    big = np.zeros((C, H + 2, W + 2))
    big[:, 1:-1, 1:-1] = maps
    return np.array(
        [
            [
                [max(0, (big[:, i : i + 3, j : j + 3] * k).sum()) for j in range(W)]
                for i in range(H)
            ]
            for k in kernel
        ]
    )


def test_the_maps_of_all_layers_are_kept():
    x = np.random.default_rng(0).normal(size=(3, 5, 4))
    out = dense_block(x, some_kernels(3, [2, 4, 1], 1))
    assert out.shape == (10, 5, 4) and np.array_equal(out[:3], x)


def test_each_layer_reads_everything_before_it():
    x, kernels = (
        np.random.default_rng(2).normal(size=(2, 4, 4)),
        some_kernels(2, [3, 1, 2], 3),
    )
    out = dense_block(x, kernels)
    seen = 2
    for kernel in kernels:
        assert np.allclose(
            out[seen : seen + len(kernel)], one_layer(out[:seen], kernel)
        )
        seen += len(kernel)


def test_new_maps_are_never_negative_and_old_ones_can_be():
    x = np.random.default_rng(4).normal(size=(2, 6, 6))
    out = dense_block(x, some_kernels(2, [3, 3], 5))
    assert out[:2].min() < 0 and out[2:].min() == 0


def test_a_block_without_layers_changes_nothing():
    x = np.random.default_rng(6).normal(size=(2, 3, 3))
    assert np.array_equal(dense_block(x, []), x)


def test_two_blocks_in_a_row_are_one_longer_block():
    x, kernels = (
        np.random.default_rng(7).normal(size=(1, 4, 5)),
        some_kernels(1, [2, 2, 3], 8),
    )
    assert np.allclose(
        dense_block(dense_block(x, kernels[:1]), kernels[1:]), dense_block(x, kernels)
    )


def test_counting_the_weights():
    assert weights(10, 4, 1) == 9 * 10 * 4 and weights(10, 4, 0) == 0
    for C, g, n in ((3, 2, 4), (16, 12, 7)):
        assert weights(C, g, n) == sum(k.size for k in some_kernels(C, [g] * n, 9))
