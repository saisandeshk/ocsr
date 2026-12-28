import numpy as np

from _load import load_solution

mod = load_solution(__file__)
pointwise_mlp, global_avg_pool, nin_logits = (
    mod.pointwise_mlp,
    mod.global_avg_pool,
    mod.nin_logits,
)


def some_layers(sizes, seed):
    rng = np.random.default_rng(seed)
    return [
        (rng.normal(size=(b, a, 1, 1)), rng.normal(size=b))
        for a, b in zip(sizes, sizes[1:])
    ]


def test_the_mean_of_each_map():
    maps = np.array([[[1.0, 2.0], [3.0, 6.0]], [[-1.0, 1.0], [0.0, 0.0]]])
    assert np.allclose(global_avg_pool(maps), [3, 0])


def test_one_layer_has_no_relu():
    layers = [(np.array([[1.0, -2.0]])[:, :, None, None], np.array([0.5]))]
    x = np.array([[[1.0, 4.0]], [[2.0, 1.0]]])
    assert np.allclose(pointwise_mlp(x, layers), [[[-2.5, 2.5]]])


def test_every_pixel_goes_through_the_same_network():
    layers, x = (
        some_layers([3, 5, 4, 2], 0),
        np.random.default_rng(1).normal(size=(3, 4, 6)),
    )
    got = pointwise_mlp(x, layers)
    assert got.shape == (2, 4, 6)
    for i in range(4):
        for j in range(6):
            h = x[:, i, j]
            for n, (kernel, bias) in enumerate(layers):
                h = kernel[:, :, 0, 0] @ h + bias
                if n < 2:
                    h = np.maximum(h, 0)
            assert np.allclose(got[:, i, j], h)


def test_evidence_against_a_class_survives():
    one, two = (
        np.array([[1.0]])[:, :, None, None],
        np.array([[1.0], [-1.0]])[:, :, None, None],
    )
    got = nin_logits(
        np.full((1, 2, 2), 3.0), [(one, np.array([0.0])), (two, np.array([0.0, 1.0]))]
    )
    assert np.allclose(got, [3, -2])


def test_the_score_is_the_mean_of_the_map():
    layers = some_layers([4, 8, 3], 4)
    for shape in ((4, 3, 3), (4, 10, 2)):
        x = np.random.default_rng(5).normal(size=shape)
        got = nin_logits(x, layers)
        assert got.shape == (3,) and np.allclose(
            got, pointwise_mlp(x, layers).mean(axis=(1, 2))
        )


def test_the_place_of_an_object_does_not_matter():
    layers, spot = (
        some_layers([3, 4, 2], 6),
        np.random.default_rng(7).normal(size=(3, 2, 2)),
    )
    scores = []
    for top, left in ((0, 0), (5, 3), (2, 6)):
        x = np.zeros((3, 8, 8))
        x[:, top : top + 2, left : left + 2] = spot
        scores.append(nin_logits(x, layers))
    assert np.allclose(scores, scores[0])


def test_the_input_stays_as_it_was():
    x, layers = (
        np.random.default_rng(8).normal(size=(3, 3, 3)),
        some_layers([3, 3, 3], 9),
    )
    before = x.copy()
    nin_logits(x, layers)
    assert np.array_equal(x, before)
