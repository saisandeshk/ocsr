import numpy as np

from _load import load_solution

_module = load_solution(__file__)
reliability_diagram = _module.reliability_diagram
expected_calibration_error = _module.expected_calibration_error


def test_two_bins_by_hand():
    said, came_true, counts = reliability_diagram(
        np.array([0, 1, 1, 1]), np.array([0.1, 0.2, 0.8, 0.9]), 2
    )
    assert (
        np.allclose(said, [0.15, 0.85])
        and np.allclose(came_true, [0.5, 1.0])
        and counts.tolist() == [2, 2]
    )


def test_a_border_belongs_to_the_upper_bin():
    for i in range(10):
        _, _, counts = reliability_diagram(np.array([1]), np.array([i / 10]), 10)
        assert counts.argmax() == i, f"{i / 10} is in bin {counts.argmax()}"


def test_the_1_is_in_the_last_bin():
    said, _, counts = reliability_diagram(np.array([1, 0]), np.array([1.0, 0.0]), 5)
    assert counts.tolist() == [1, 0, 0, 0, 1] and said[-1] == 1.0


def test_empty_bins_have_0_and_do_no_harm():
    with np.errstate(all="raise"):
        said, came_true, counts = reliability_diagram(
            np.array([1, 0]), np.array([0.95, 0.05]), 10
        )
    assert said.shape == came_true.shape == counts.shape == (10,)
    assert not said[1:9].any() and not came_true[1:9].any() and not counts[1:9].any()


def test_the_error_weights_each_bin_by_its_cases():
    labels, said = (
        np.array([0, 1, 1, 1, 1, 1]),
        np.array([0.1, 0.2, 0.8, 0.9, 0.8, 0.9]),
    )
    assert np.isclose(
        expected_calibration_error(labels, said, 2), 2 / 6 * 0.35 + 4 / 6 * 0.15
    )


def test_a_model_that_keeps_its_word():
    labels = np.array([1] * 3 + [0] * 7 + [1] * 8 + [0] * 2)
    assert (
        abs(expected_calibration_error(labels, np.array([0.3] * 10 + [0.8] * 10)))
        < 1e-12
    )


def test_a_model_that_is_far_too_sure():
    assert np.isclose(
        expected_calibration_error(np.array([1, 0, 0, 0]), np.full(4, 0.95)), 0.7
    )


def test_the_same_order_and_other_numbers():
    rng = np.random.default_rng(0)
    p = rng.random(20000)
    labels = (rng.random(20000) < p).astype(int)
    assert expected_calibration_error(labels, p) < 0.02
    # The square of p keeps the order, and is p - p^2 too low, which is 1/6 on average.
    assert np.isclose(expected_calibration_error(labels, p**2), 1 / 6, atol=0.01)


def test_the_result_is_a_float_and_nothing_is_changed():
    y, p = np.array([1, 0]), np.array([0.7, 0.2])
    assert type(expected_calibration_error(y, p)) is float
    assert np.array_equal(y, [1, 0]) and np.array_equal(p, [0.7, 0.2])
