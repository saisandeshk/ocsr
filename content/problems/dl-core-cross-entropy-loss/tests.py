import numpy as np

from _load import load_solution

_module = load_solution(__file__)
forward, backward = _module.cross_entropy_forward, _module.cross_entropy_backward


def test_equal_scores_give_the_logarithm_of_the_number_of_classes():
    assert np.isclose(forward(np.zeros((1, 10)), np.array([3])), np.log(10))


def test_probabilities_that_one_can_see():
    # Scores log 1, log 2 and log 5 have the probabilities 1/8, 2/8 and 5/8.
    logits = np.log([[1.0, 2.0, 5.0], [1.0, 2.0, 5.0]])
    assert np.allclose(
        forward(logits, np.array([2, 0]), "none"), [np.log(8 / 5), np.log(8)]
    )


def test_the_sum_and_the_mean_over_the_rows():
    logits = np.log([[1.0, 2.0, 5.0], [1.0, 2.0, 5.0]])
    target = np.array([2, 0])
    assert np.isclose(forward(logits, target, "sum"), np.log(8 / 5) + np.log(8))
    assert np.isclose(forward(logits, target), (np.log(8 / 5) + np.log(8)) / 2)


def test_large_scores_do_not_overflow():
    logits = np.array([[1000.0, 0.0], [1000.0, 0.0], [-1000.0, 0.0]])
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        assert np.allclose(
            forward(logits, np.array([1, 0, 0]), "none"), [1000, 0, 1000]
        )
        assert np.allclose(
            backward(logits, np.array([1, 0, 0]), "sum"), [[1, -1], [0, 0], [-1, 1]]
        )


def test_the_gradient_is_the_probability_less_1_at_the_right_class():
    logits = np.log([[1.0, 2.0, 5.0], [1.0, 2.0, 5.0]])
    want = np.array([[1, 2, 5 - 8], [1 - 8, 2, 5]]) / 8
    assert np.allclose(backward(logits, np.array([2, 0]), "sum"), want)
    assert np.allclose(backward(logits, np.array([2, 0])), want / 2)


def test_the_same_numbers_as_pytorch():
    # torch.nn.functional.cross_entropy and its gradient, for these logits.
    logits = np.array([[2.0, 1.0, 0.1], [0.5, 2.5, 0.3]])
    target = np.array([0, 2])
    assert np.isclose(forward(logits, target), 1.4185397696)
    want = [[-0.1705, 0.1212, 0.0493], [0.0543, 0.4012, -0.4555]]
    assert np.allclose(backward(logits, target), want, atol=1e-4)


def test_every_row_can_have_a_gradient_of_its_own():
    logits = np.zeros((2, 2))
    got = backward(logits, np.array([0, 0]), "none", grad_output=np.array([1.0, 10.0]))
    assert np.allclose(got, [[-0.5, 0.5], [-5, 5]])


def test_the_scores_of_a_language_model():
    # Two texts of three tokens and a vocabulary of four.
    # The mean is over all six tokens.
    rng = np.random.default_rng(0)
    logits, target = rng.normal(size=(2, 3, 4)), rng.integers(0, 4, size=(2, 3))
    assert forward(logits, target, "none").shape == (2, 3)
    assert np.isclose(
        forward(logits, target), forward(logits.reshape(6, 4), target.reshape(6))
    )
    got = backward(logits, target)
    assert got.shape == (2, 3, 4)
    for i in np.ndindex(logits.shape):
        step = np.zeros(logits.shape)
        step[i] = 1e-5
        slope = (forward(logits + step, target) - forward(logits - step, target)) / 2e-5
        assert np.isclose(got[i], slope)


def test_the_arrays_stay_as_they_were():
    logits, target = np.array([[1.0, 2.0]]), np.array([1])
    forward(logits, target)
    backward(logits, target)
    assert np.array_equal(logits, [[1.0, 2.0]])
    assert np.array_equal(target, [1])
