import numpy as np
import pytest
from _load import load_solution

_module = load_solution(__file__)
best_constant = _module.best_constant
constant_error = _module.constant_error

DELAYS = np.array([0.0, 1, 2, 2, 3, 4, 120])


def test_the_mean_the_median_and_a_quantile():
    assert np.isclose(best_constant(DELAYS, "squared"), 132 / 7)
    assert best_constant(DELAYS, "absolute") == 2.0
    assert best_constant(np.arange(11.0), "pinball", q=0.9) == 9.0


def test_no_other_number_has_a_smaller_loss():
    rng = np.random.default_rng(0)
    y = rng.exponential(5, size=41)
    for loss, q in (
        ("squared", 0.5),
        ("absolute", 0.5),
        ("pinball", 0.2),
        ("pinball", 0.75),
    ):
        best = constant_error(y, y, loss, q)
        for c in np.linspace(0, y.max(), 200):
            # A training set of one number has this number as its best one.
            assert constant_error(np.array([c]), y, loss, q) >= best - 1e-12, (loss, q)


def test_the_number_comes_from_the_training_values():
    assert np.isclose(
        constant_error(np.array([0.0, 2.0]), np.array([4.0, 1.0]), "squared"),
        (9 + 0) / 2,
    )
    assert np.isclose(
        constant_error(np.array([0.0, 1.0, 50.0]), np.array([4.0, 0.0]), "absolute"),
        (3 + 1) / 2,
    )


def test_too_low_and_too_high_cost_differently():
    # The number is 10. Two too low costs 2 * 0.9, two too high 2 * 0.1.
    ten = np.array([10.0])
    assert np.isclose(constant_error(ten, np.array([12.0]), "pinball", q=0.9), 1.8)
    assert np.isclose(constant_error(ten, np.array([8.0]), "pinball", q=0.9), 0.2)


def test_the_middle_quantile_is_the_median():
    assert best_constant(DELAYS, "pinball", q=0.5) == best_constant(DELAYS, "absolute")
    y = np.array([1.0, 5.0, 2.0])
    assert np.isclose(
        constant_error(DELAYS, y, "pinball", 0.5),
        constant_error(DELAYS, y, "absolute") / 2,
    )


def test_an_unknown_loss_is_an_error():
    with pytest.raises(ValueError):
        best_constant(DELAYS, "cubic")
    with pytest.raises(ValueError):
        constant_error(DELAYS, DELAYS, "cubic")


def test_the_results_are_floats():
    assert type(best_constant(np.array([1, 2]), "squared")) is float
    assert (
        type(constant_error(np.array([1, 2]), np.array([3]), "pinball", 0.3)) is float
    )
