import numpy as np

from _load import load_solution

mod = load_solution(__file__)
nearest_upsample_2x, fpn_merge, pyramid = (
    mod.nearest_upsample_2x,
    mod.fpn_merge,
    mod.pyramid,
)


def kernel(D, C, seed):
    return np.random.default_rng(seed).normal(size=(D, C, 1, 1))


def test_every_pixel_becomes_a_square():
    x = np.array([[[1, 2, 3]], [[4, 5, 6]]])
    want = [[[1, 1, 2, 2, 3, 3]] * 2, [[4, 4, 5, 5, 6, 6]] * 2]
    assert np.array_equal(nearest_upsample_2x(x), want)


def test_one_step_adds_both_sides():
    rng = np.random.default_rng(0)
    high, low, K = (
        rng.normal(size=(5, 6, 4)),
        rng.normal(size=(2, 3, 2)),
        kernel(2, 5, 1),
    )
    got = fpn_merge(high, low, K)
    assert got.shape == (2, 6, 4)
    for i in range(6):
        for j in range(4):
            assert np.allclose(
                got[:, i, j], K[:, :, 0, 0] @ high[:, i, j] + low[:, i // 2, j // 2]
            )


def test_the_smallest_stage_is_only_convolved():
    x, K = np.random.default_rng(2).normal(size=(3, 2, 2)), kernel(4, 3, 3)
    got = pyramid([x], [K])
    assert len(got) == 1 and np.allclose(got[0], np.tensordot(K[:, :, 0, 0], x, axes=1))


def test_the_results_come_in_the_order_of_the_stages():
    rng = np.random.default_rng(4)
    stages = [rng.normal(size=s) for s in ((2, 16, 8), (3, 8, 4), (5, 4, 2), (7, 2, 1))]
    kernels = [kernel(6, len(s), i) for i, s in enumerate(stages)]
    got = pyramid(stages, kernels)
    assert [m.shape for m in got] == [(6, 16, 8), (6, 8, 4), (6, 4, 2), (6, 2, 1)]
    for i in range(3):
        assert np.allclose(got[i], fpn_merge(stages[i], got[i + 1], kernels[i]))


def test_the_smallest_stage_reaches_the_largest():
    rng = np.random.default_rng(5)
    stages = [
        rng.normal(size=(1, 8, 8)),
        rng.normal(size=(1, 4, 4)),
        rng.normal(size=(1, 2, 2)),
    ]
    kernels = [np.ones((1, 1, 1, 1))] * 3
    before = pyramid(stages, kernels)[0]
    stages[2] = stages[2] + np.array([[[0, 0], [5, 0]]])
    moved = pyramid(stages, kernels)[0] - before
    want = np.zeros((8, 8))
    want[4:, :4] = 5
    assert np.allclose(moved[0], want)


def test_the_stages_stay_as_they_were():
    stages = [np.ones((1, 4, 4)), np.ones((1, 2, 2))]
    pyramid(stages, [np.ones((1, 1, 1, 1))] * 2)
    assert len(stages) == 2 and all(np.all(s == 1) for s in stages)
