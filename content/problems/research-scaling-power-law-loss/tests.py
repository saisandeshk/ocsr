import numpy as np
import pytest
from solution import growth, loss, weights_for


def test_a_law_with_a_half_as_exponent_is_a_root():
    assert loss(4.0, critical=100.0, alpha=0.5) == pytest.approx(5.0)


def test_many_models_at_once():
    got = loss(np.array([[1.0, 4.0], [25.0, 100.0]]), critical=100.0, alpha=0.5)
    np.testing.assert_allclose(got, [[10, 5], [2, 1]])


def test_the_number_of_weights_is_found_again():
    for n in (1e5, 3e9, 1.7e13):
        assert weights_for(loss(n)) == pytest.approx(n)
    assert weights_for(5.0, critical=100.0, alpha=0.5) == pytest.approx(4.0)


def test_half_the_loss_takes_four_times_the_size_for_a_root():
    assert growth(0.5, alpha=0.5) == pytest.approx(4.0)


def test_ten_percent_less_takes_four_times_the_size():
    assert growth(0.9) == pytest.approx(4.0, abs=0.01)


def test_growing_by_the_factor_gives_the_share():
    for share in (0.99, 0.7, 0.3):
        assert loss(1e8 * growth(share)) / loss(1e8) == pytest.approx(share)


def test_a_worse_loss_allows_a_smaller_model():
    assert growth(1.0) == pytest.approx(1.0)
    assert growth(1.1) < 0.5


def test_the_same_factor_everywhere_gives_the_same_share():
    n = np.geomspace(1e4, 1e12, 9)
    np.testing.assert_allclose(loss(10 * n) / loss(n), 10**-0.076)


def test_a_single_model_gives_a_float():
    assert (
        isinstance(loss(1e9), float)
        and isinstance(weights_for(2.0), float)
        and isinstance(growth(0.5), float)
    )
