import numpy as np

from _load import load_solution

mod = load_solution(__file__)
tokens, features, classify, random_params = (
    mod.tokens,
    mod.features,
    mod.classify,
    mod.random_params,
)


def small(seed=0, **other):
    shape = dict(C=2, side=8, p=4, D=8, layers=2, classes=3)
    params = random_params(**{**shape, **other}, seed=seed)
    return params, np.random.default_rng(seed + 100).normal(size=(2, 8, 8))


def softmax(s):
    e = np.exp(s - s.max())
    return e / e.sum()


def test_the_class_token_stands_in_front():
    params, image = small()
    got = tokens(image, params)
    assert got.shape == (5, 8) and np.allclose(
        got[0], params["cls"] + params["positions"][0]
    )


def test_the_patches_follow_with_their_positions():
    params, image = small(1)
    got = tokens(image, params)
    for n, (i, j) in enumerate([(0, 0), (0, 4), (4, 0), (4, 4)]):
        patch = image[:, i : i + 4, j : j + 4]
        want = [
            (params["kernel"][d] * patch).sum() + params["bias"][d] for d in range(8)
        ]
        assert np.allclose(got[1 + n], want + params["positions"][1 + n])


def test_without_blocks_only_the_layer_norm_is_left():
    params, image = small(2, layers=0)
    params["gamma"], params["beta"] = np.arange(8.0), np.full(8, 0.5)
    x = tokens(image, params)
    normed = (x - x.mean(axis=1, keepdims=True)) / np.sqrt(
        x.var(axis=1, keepdims=True) + 1e-5
    )
    assert np.allclose(features(image, 2, params), normed * params["gamma"] + 0.5)


def test_the_class_is_read_from_the_class_token():
    params, image = small(3)
    params["head_bias"] = np.array([0.0, 1.0, -2.0])
    x = features(image, 2, params)
    assert np.allclose(
        classify(image, 2, params), softmax(params["head"] @ x[0] + params["head_bias"])
    )


def test_the_mean_is_that_of_the_patches_alone():
    params, image = small(4)
    x = features(image, 4, params)
    want = softmax(params["head"] @ (x[1] + x[2] + x[3] + x[4]) / 4)
    assert np.allclose(classify(image, 4, params, pool="mean"), want)


def test_every_patch_reaches_the_class_token():
    params, image = small(5)
    before = classify(image, 2, params)
    for i, j in ((0, 0), (0, 4), (4, 0), (4, 4)):
        changed = image.copy()
        changed[:, i : i + 4, j : j + 4] = 0
        assert not np.allclose(classify(changed, 2, params), before)


def test_the_positions_tell_the_order_of_the_patches():
    params, image = small(6)
    swapped = np.concatenate([image[:, 4:], image[:, :4]], axis=1)
    assert not np.allclose(classify(image, 2, params), classify(swapped, 2, params))
    params["positions"] = np.zeros_like(params["positions"])
    assert np.allclose(classify(image, 2, params), classify(swapped, 2, params))


def test_large_scores_do_no_harm():
    params, image = small(7)
    params["head_bias"] = np.array([5000.0, 0.0, -5000.0])
    before = {k: v.copy() for k, v in params.items() if k != "blocks"}
    with np.errstate(over="raise", invalid="raise"):
        assert np.allclose(classify(image, 2, params), [1, 0, 0])
    assert all(np.array_equal(params[k], v) for k, v in before.items())
