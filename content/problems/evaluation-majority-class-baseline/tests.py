import numpy as np
import pytest
from _load import load_solution

baselines = load_solution(__file__).baselines


def test_nine_in_ten_are_a_0():
    got = baselines(np.array([0] * 90 + [1] * 10), np.array([0] * 45 + [1] * 5))
    assert np.isclose(got["majority"], 0.9) and np.isclose(got["dice"], 0.82)
    assert np.isclose(got["log_loss"], -0.9 * np.log(0.9) - 0.1 * np.log(0.1))


def test_the_majority_is_that_of_the_training():
    # In the test, the other class is more frequent.
    assert np.isclose(
        baselines(np.array([1, 1, 0]), np.array([0, 0, 0, 1]))["majority"], 0.25
    )


def test_of_equally_frequent_classes_the_smallest():
    assert baselines(np.array([5, 2, 5, 2]), np.array([2, 2, 5]))[
        "majority"
    ] == pytest.approx(2 / 3)


def test_the_shares_can_differ_in_the_test():
    got = baselines(np.array([0, 0, 0, 1]), np.array([1, 1, 0, 0]))
    assert np.isclose(got["dice"], (0.25 + 0.25 + 0.75 + 0.75) / 4)
    assert np.isclose(got["log_loss"], -(np.log(0.25) + np.log(0.75)) / 2)


def test_a_class_that_never_came_up():
    got = baselines(np.array([0, 0]), np.array([0, 7]))
    assert np.isclose(got["majority"], 0.5) and np.isclose(got["dice"], 0.5)
    assert np.isclose(got["log_loss"], -np.log(1e-12) / 2)


def test_the_average_agrees_with_drawing():
    rng = np.random.default_rng(0)
    train, test = (
        rng.choice(3, size=60, p=[0.5, 0.3, 0.2]),
        rng.choice(3, size=4000, p=[0.4, 0.4, 0.2]),
    )
    drawn = rng.choice(train, size=test.size * 20).reshape(20, -1)
    assert abs(baselines(train, test)["dice"] - np.mean(drawn == test)) < 0.01


def test_labels_can_be_words():
    got = baselines(np.array(["no", "no", "yes"]), np.array(["no", "yes"]))
    assert got["majority"] == 0.5 and np.isclose(got["dice"], 0.5)


def test_guessing_never_beats_the_majority_on_the_same_labels():
    rng = np.random.default_rng(1)
    for _ in range(50):
        y = rng.integers(0, 4, size=20)
        got = baselines(y, y)
        assert got["dice"] <= got["majority"] + 1e-12


def test_an_empty_set_is_an_error():
    for a, b in (([], [1]), ([1], [])):
        with pytest.raises(ValueError):
            baselines(np.array(a), np.array(b))


def test_the_results_are_floats():
    assert all(
        type(v) is float for v in baselines(np.array([0, 1, 1]), np.array([1])).values()
    )
