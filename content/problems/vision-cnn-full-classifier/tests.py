import numpy as np

from _load import load_solution

_module = load_solution(__file__)
full_cnn_classifier = _module.full_cnn_classifier
stack_cnn_blocks = load_solution("vision-cnn-stack-blocks").stack_cnn_blocks


def network(rng, classes=3):
    """Two blocks and a last layer for images of 2 x 14 x 12,
    whose maps are 4 x 2 x 1 at the end."""
    kernels = [rng.normal(size=(3, 2, 3, 3)), rng.normal(size=(4, 3, 3, 3))]
    return kernels, rng.normal(size=(classes, 8)), rng.normal(size=classes)


def test_two_filters_tell_upright_from_level_lines():
    # A filter answers 6 where it lies on its line, in two of its four areas.
    # With weights of 0.2 the score is 2.4.
    upright = np.zeros((1, 6, 6))
    upright[0, :, 2] = 1.0
    line = np.array([[-1.0, 2.0, -1.0]] * 3)
    fc_weight = np.array([[0.2] * 4 + [0.0] * 4, [0.0] * 4 + [0.2] * 4])
    images = np.stack([upright, upright.transpose(0, 2, 1)])
    probs, loss = full_cnn_classifier(
        images, [np.array([[line], [line.T]])], fc_weight, np.zeros(2), np.array([0, 1])
    )
    p = np.exp(2.4) / (np.exp(2.4) + 1)
    assert np.allclose(probs, [[p, 1 - p], [1 - p, p]])
    assert np.isclose(loss, -np.log(p))


def test_every_step_is_in_its_place():
    rng = np.random.default_rng(0)
    images = rng.normal(size=(5, 2, 14, 12))
    kernels, fc_weight, fc_bias = network(rng)
    probs = full_cnn_classifier(images, kernels, fc_weight, fc_bias)
    assert isinstance(probs, np.ndarray)
    assert probs.shape == (5, 3)
    for image, row in zip(images, probs):
        scores = fc_weight @ stack_cnn_blocks(image, kernels).ravel() + fc_bias
        assert np.allclose(row, np.exp(scores) / np.exp(scores).sum())


def test_with_labels_the_loss_comes_too():
    rng = np.random.default_rng(1)
    images, labels = rng.normal(size=(5, 2, 14, 12)), np.array([0, 2, 1, 1, 0])
    kernels, fc_weight, fc_bias = network(rng)
    fc_weight = fc_weight / 10  # small scores, so that no probability gets near 0
    probs, loss = full_cnn_classifier(images, kernels, fc_weight, fc_bias, labels)
    assert np.allclose(probs, full_cnn_classifier(images, kernels, fc_weight, fc_bias))
    assert np.isclose(
        loss, -np.mean([np.log(row[label]) for row, label in zip(probs, labels)])
    )
    assert isinstance(loss, float)


def test_an_image_does_not_depend_on_its_batch():
    rng = np.random.default_rng(2)
    images = rng.normal(size=(4, 2, 14, 12))
    parts = network(rng)
    together = full_cnn_classifier(images, *parts)
    assert np.allclose(together[2:3], full_cnn_classifier(images[2:3], *parts))


def test_the_size_of_the_pooling_can_be_chosen():
    # 8 pixels, 6 after the convolution, 2 after a pooling of 3.
    # All numbers are 9, and there are four of them.
    images, kernels = np.ones((1, 1, 8, 8)), [np.ones((1, 1, 3, 3))]
    fc_weight = np.array([[0.01] * 4, [0.0] * 4])
    probs = full_cnn_classifier(images, kernels, fc_weight, np.zeros(2), pool_size=3)
    assert np.allclose(probs[0, 0] / probs[0, 1], np.exp(0.36))


def test_a_prediction_that_is_very_wrong_has_an_exact_loss():
    # The scores are the biases.
    # The right class lies 2000 below the other, and in the second image it is on top.
    images, kernels = np.zeros((2, 1, 4, 4)), [np.ones((1, 1, 3, 3))]
    fc_weight, fc_bias = np.zeros((2, 1)), np.array([1000.0, -1000.0])
    with np.errstate(over="raise", divide="raise", invalid="raise"):
        probs, loss = full_cnn_classifier(
            images, kernels, fc_weight, fc_bias, np.array([1, 0])
        )
    assert np.allclose(probs, [[1, 0], [1, 0]])
    assert np.isclose(loss, 1000)


def test_the_arrays_stay_as_they_were():
    rng = np.random.default_rng(3)
    images = rng.normal(size=(2, 2, 14, 12))
    kernels, fc_weight, fc_bias = network(rng)
    arrays = [images, *kernels, fc_weight, fc_bias]
    before = [a.copy() for a in arrays]
    full_cnn_classifier(images, kernels, fc_weight, fc_bias, np.array([0, 1]))
    assert all(np.array_equal(a, b) for a, b in zip(arrays, before))
