import numpy as np

from _load import load_solution

_module = load_solution(__file__)
sample_lambda = _module.sample_lambda
mixup = _module.mixup

CAT, DOG = np.array([1.0, 0.0]), np.array([0.0, 1.0])


def test_images_and_labels_with_the_same_shares():
    x, y = mixup(np.array([[10.0, 20.0]]), CAT, np.array([[0.0, 40.0]]), DOG, 0.75)
    assert np.allclose(x, [[7.5, 25]]) and np.allclose(y, [0.75, 0.25])


def test_the_two_ends_are_the_images_themselves():
    rng = np.random.default_rng(0)
    a, b = rng.normal(size=(3, 4, 4)), rng.normal(size=(3, 4, 4))
    assert np.allclose(mixup(a, CAT, b, DOG, 1.0)[0], a) and np.allclose(
        mixup(a, CAT, b, DOG, 0.0)[0], b
    )


def test_two_images_of_the_same_class():
    assert np.allclose(mixup(np.zeros(2), CAT, np.ones(2), CAT, 0.3)[1], CAT)


def test_a_label_still_adds_up_to_1():
    y1, y2 = np.array([0.1, 0.2, 0.7]), np.array([0.0, 1.0, 0.0])
    assert np.isclose(mixup(np.zeros(1), y1, np.zeros(1), y2, 0.37)[1].sum(), 1)


def test_images_in_8_bits():
    a, b = np.array([[200, 0]], dtype=np.uint8), np.array([[100, 255]], dtype=np.uint8)
    assert np.allclose(mixup(a, CAT, b, DOG, 0.5)[0], [[150, 127.5]])
    assert np.allclose(mixup(b, CAT, a, DOG, 0.5)[0], [[150, 127.5]])


def test_the_share_is_drawn_once():
    got = sample_lambda(0.4, np.random.default_rng(3))
    assert type(got) is float and got == np.random.default_rng(3).beta(0.4, 0.4)


def test_alpha_says_how_strongly_is_mixed():
    rng = np.random.default_rng(1)
    middle = [
        np.mean([0.25 < sample_lambda(a, rng) < 0.75 for _ in range(1000)])
        for a in (0.2, 1.0, 8.0)
    ]
    assert middle[0] < 0.25 and 0.4 < middle[1] < 0.6 and middle[2] > 0.9


def test_nothing_that_was_passed_in_is_changed():
    a, b = np.ones(3), np.zeros(3)
    mixup(a, CAT, b, DOG, 0.5)
    assert (a == 1).all() and (b == 0).all() and CAT.tolist() == [1, 0]
