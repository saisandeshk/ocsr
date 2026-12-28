import numpy as np

from _load import load_solution

mod = load_solution(__file__)
magnitude_prune, prune_together = mod.magnitude_prune, mod.prune_together


def test_the_smallest_weights_go():
    w = np.array([[0.5, -0.1, 2.0], [-3.0, 0.2, -0.05]])
    np.testing.assert_array_equal(
        magnitude_prune(w, 0.5), [[0.5, 0, 2.0], [-3.0, 0, 0]]
    )


def test_nothing_or_everything_can_go():
    w = np.array([1.0, -2.0, 3.0])
    assert magnitude_prune(w, 0.0).tolist() == [1, -2, 3] and magnitude_prune(
        w, 1.0
    ).tolist() == [0, 0, 0]


def test_the_number_is_rounded_down():
    w = np.arange(1.0, 11.0)
    assert (
        np.count_nonzero(magnitude_prune(w, 0.39)) == 7
        and np.count_nonzero(magnitude_prune(w, 0.09)) == 10
    )


def test_of_equal_weights_the_first_ones_go():
    w = np.array([[2, -2, 1], [2, -2, 2]])
    assert magnitude_prune(w, 0.5).tolist() == [[0, 0, 0], [2, -2, 2]]


def test_the_original_and_its_type_stay():
    w = np.array([0.1, 0.2, 0.3], dtype=np.float32)
    pruned = magnitude_prune(w, 0.4)
    assert pruned.dtype == np.float32 and w[0] == np.float32(0.1) and pruned is not w


def test_layers_are_compared_with_each_other():
    layers = {
        "a": np.array([[1.0, 5.0], [0.3, 4.0]]),
        "b": np.array([0.2, -0.1, 0.4, 6.0]),
    }
    pruned = prune_together(layers, 0.5)
    assert list(pruned) == ["a", "b"]
    assert pruned["a"].tolist() == [[1.0, 5.0], [0, 4.0]] and pruned["b"].tolist() == [
        0,
        0,
        0,
        6.0,
    ]


def test_a_layer_of_small_weights_can_lose_everything():
    rng = np.random.default_rng(1)
    layers = {
        "large": rng.normal(size=(10, 30)) + 10,
        "small": rng.normal(size=(4, 5)) / 100,
    }
    pruned = prune_together(layers, 0.1)
    assert (
        np.count_nonzero(pruned["small"]) == 0
        and np.count_nonzero(pruned["large"]) == 288
    )
    assert np.count_nonzero(layers["small"]) == 20


def test_equal_weights_in_several_layers_go_in_their_order():
    layers = {"b": np.array([1.0, 1.0]), "a": np.array([[1.0], [1.0]])}
    pruned = prune_together(layers, 0.75)
    assert pruned["b"].tolist() == [0, 0] and pruned["a"].tolist() == [[0], [1]]
