import numpy as np

from _load import load_solution

_module = load_solution(__file__)
smooth_labels, smoothed_loss = _module.smooth_labels, _module.smoothed_loss


def test_every_class_gets_its_part_of_the_share():
    # 0.7 + 0.3 / 3 for the right class, and 0.3 / 3 for the others.
    assert np.allclose(
        smooth_labels(np.array([1.0, 0.0, 0.0]), 0.3, 3), [0.8, 0.1, 0.1]
    )


def test_smoothed_labels_still_sum_to_one():
    got = smooth_labels(np.eye(5)[[0, 3, 3]], 0.25, 5)
    assert got.shape == (3, 5)
    assert np.allclose(got.sum(axis=1), 1)


def test_none_and_all_of_the_share():
    one_hot = np.array([0.0, 1.0, 0.0, 0.0])
    assert np.allclose(smooth_labels(one_hot, 0.0, 4), one_hot)
    assert np.allclose(smooth_labels(one_hot, 1.0, 4), 0.25)


def test_a_loss_by_hand():
    # The scores log 3 and 0 give the probabilities 3/4 and 1/4,
    # and the labels are 0.9 and 0.1.
    got = smoothed_loss(np.array([[np.log(3), 0.0]]), np.array([0]), 0.2)
    assert np.isclose(got, -0.9 * np.log(3 / 4) - 0.1 * np.log(1 / 4))
    assert isinstance(got, float)


def test_without_smoothing_it_is_the_usual_loss():
    logits = np.log(np.array([[0.5, 0.25, 0.25], [0.1, 0.1, 0.8]]))
    assert np.isclose(
        smoothed_loss(logits, np.array([1, 2]), 0.0), -(np.log(0.25) + np.log(0.8)) / 2
    )


def test_the_loss_is_a_mean_over_the_examples():
    rng = np.random.default_rng(0)
    logits, labels = rng.normal(size=(7, 4)), rng.integers(0, 4, size=7)
    single = [
        smoothed_loss(logits[i : i + 1], labels[i : i + 1], 0.1) for i in range(7)
    ]
    assert np.isclose(smoothed_loss(logits, labels, 0.1), np.mean(single))


def test_the_same_amount_on_all_scores_changes_nothing():
    logits = np.array([[1.0, 2.0, 0.5]])
    assert np.isclose(
        smoothed_loss(logits + 50, np.array([2]), 0.1),
        smoothed_loss(logits, np.array([2]), 0.1),
    )


def test_large_scores_give_a_finite_loss():
    # log p is 0 for the first class and -1000 for the second,
    # and the labels are 0.95 and 0.05.
    with np.errstate(over="raise", divide="raise", invalid="raise"):
        assert np.isclose(
            smoothed_loss(np.array([[1000.0, 0.0]]), np.array([0]), 0.1), 50
        )
        assert np.isclose(
            smoothed_loss(np.array([[-1000.0, 0.0]]), np.array([0]), 0.1), 950
        )
        # An example with small scores beside one with large ones: 50 and log 2.
        mixed = smoothed_loss(
            np.array([[1000.0, 0.0], [0.0, 0.0]]), np.array([0, 1]), 0.1
        )
        assert np.isclose(mixed, (50 + np.log(2)) / 2)


def test_the_best_distance_between_the_scores_is_finite():
    # For s = 0.1 and four classes the labels are 0.925 and 0.025,
    # and the logarithm of their ratio is log 37.
    loss = lambda d: smoothed_loss(np.array([[d, 0.0, 0.0, 0.0]]), np.array([0]), 0.1)
    best = np.log(37)
    assert loss(best) < loss(best - 0.1)
    assert loss(best) < loss(best + 0.1)


def test_the_arrays_stay_as_they_were():
    logits, labels = np.array([[1.0, 2.0]]), np.array([1])
    smoothed_loss(logits, labels, 0.1)
    assert np.array_equal(logits, [[1, 2]])
    assert np.array_equal(labels, [1])
