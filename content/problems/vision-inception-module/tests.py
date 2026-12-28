import numpy as np

from _load import load_solution

mod = load_solution(__file__)
same_conv, inception, weights = mod.same_conv, mod.inception, mod.weights


def some_kernels(C, seed, sizes=(2, 3, 4, 2, 5, 1)):
    rng, (one, r3, three, r5, five, pool) = np.random.default_rng(seed), sizes
    return {
        "one": rng.normal(size=(one, C, 1, 1)),
        "reduce3": rng.normal(size=(r3, C, 1, 1)),
        "three": rng.normal(size=(three, r3, 3, 3)),
        "reduce5": rng.normal(size=(r5, C, 1, 1)),
        "five": rng.normal(size=(five, r5, 5, 5)),
        "pool": rng.normal(size=(pool, C, 1, 1)),
    }


def test_the_frame_keeps_the_size():
    image = np.arange(1.0, 7).reshape(1, 2, 3)
    assert np.allclose(
        same_conv(image, np.ones((1, 1, 3, 3))), [[[12, 21, 16], [12, 21, 16]]]
    )
    for k in (1, 3, 5):
        assert same_conv(np.ones((2, 4, 6)), np.ones((3, 2, k, k))).shape == (3, 4, 6)


def test_the_filters_agree_with_a_loop():
    rng = np.random.default_rng(0)
    x, kernel = rng.normal(size=(2, 5, 4)), rng.normal(size=(3, 2, 5, 5))
    big = np.zeros((2, 9, 8))
    big[:, 2:7, 2:6] = x
    got = same_conv(x, kernel)
    for o in range(3):
        for i in range(5):
            for j in range(4):
                assert np.isclose(
                    got[o, i, j],
                    max(0, (big[:, i : i + 5, j : j + 5] * kernel[o]).sum()),
                )


def test_the_branches_follow_each_other():
    x, kernels = np.random.default_rng(1).normal(size=(3, 6, 5)), some_kernels(3, 2)
    out = inception(x, kernels)
    assert out.shape == (2 + 4 + 5 + 1, 6, 5)
    assert np.allclose(out[:2], same_conv(x, kernels["one"]))
    assert np.allclose(
        out[2:6], same_conv(same_conv(x, kernels["reduce3"]), kernels["three"])
    )
    assert np.allclose(
        out[6:11], same_conv(same_conv(x, kernels["reduce5"]), kernels["five"])
    )


def test_the_frame_never_wins_the_maximum():
    x, kernels = -np.arange(1.0, 13).reshape(1, 3, 4), some_kernels(1, 3)
    kernels["pool"] = np.array([[[[-1.0]]]])
    want = [
        [
            min(
                -x[0, a, b]
                for a in range(3)
                for b in range(4)
                if abs(a - i) < 2 and abs(b - j) < 2
            )
            for j in range(4)
        ]
        for i in range(3)
    ]
    assert np.allclose(inception(x, kernels)[-1], want)


def test_a_reduction_has_a_relu_of_its_own():
    kernels = some_kernels(1, 4, (1, 1, 1, 1, 1, 1))
    kernels["reduce3"], kernels["three"] = (
        -np.ones((1, 1, 1, 1)),
        np.zeros((1, 1, 3, 3)),
    )
    kernels["three"][0, 0, 1, 1] = -1
    # Minus times minus would give the picture back,
    # but the ReLU in between cuts it off.
    assert np.all(inception(np.ones((1, 4, 4)), kernels)[1] == 0)


def test_counting_weights_and_biases():
    assert (
        weights({"a": (2, 3, 5, 5)}) == 2 * 76
        and weights({"a": (4, 7, 1, 1), "b": (1, 1, 3, 3)}) == 42
    )
    module = {
        "one": (64, 192, 1, 1),
        "reduce3": (96, 192, 1, 1),
        "three": (128, 96, 3, 3),
    }
    module |= {
        "reduce5": (16, 192, 1, 1),
        "five": (32, 16, 5, 5),
        "pool": (32, 192, 1, 1),
    }
    assert weights(module) == 163_696


def test_the_input_stays_as_it_was():
    x, kernels = np.ones((2, 4, 4)), some_kernels(2, 5)
    inception(x, kernels)
    assert np.all(x == 1)
