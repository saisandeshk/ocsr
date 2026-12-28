import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
wander, sigma_for, memory = mod.wander, mod.sigma_for, mod.memory


def test_three_steps_by_hand():
    # Each step keeps 0.8 and adds 0.5 * 3 * z.
    assert wander(np.array([2.0, 0.0, -1.0]), 0.8, 3.0, 0.25) == pytest.approx(
        [3, 2.4, 1.92 - 1.5]
    )


def test_without_noise_it_stays_at_zero():
    assert (
        wander(np.zeros(5), 0.3, 1.0, 1.0).tolist() == [0] * 5
        and len(wander(np.empty(0), 0.3, 1.0, 1.0)) == 0
    )


def test_with_full_pull_it_has_no_memory():
    z = np.random.default_rng(1).normal(size=20)
    assert wander(z, 1.0, 2.0, 1.0) == pytest.approx(2 * z)


def test_the_spread_is_as_ordered():
    z = np.random.default_rng(2).normal(size=200_000)
    for spread, theta, dt in ((1.0, 0.3, 1.0), (0.2, 3.0, 0.1), (5.0, 0.8, 1.0)):
        x = wander(z, theta, sigma_for(spread, theta, dt), dt)[100:]
        assert x.std() == pytest.approx(spread, rel=0.03)


def test_the_sigma_is_exact_for_large_steps():
    # With full pull, the noise is sigma * z.
    assert sigma_for(1.0, 1.0, 1.0) == pytest.approx(1) and sigma_for(
        3.0, 0.5, 1.0
    ) == pytest.approx(3 * np.sqrt(0.75))


def test_the_memory_is_the_fall_of_the_correlation():
    assert memory(0.05, 1.0) == pytest.approx(19.4957, abs=1e-3)
    x = wander(np.random.default_rng(3).normal(size=300_000), 0.1, 1.0, 1.0)
    k = round(memory(0.1, 1.0))
    assert np.corrcoef(x[:-k], x[k:])[0, 1] == pytest.approx(np.exp(-1), abs=0.04)


def test_smaller_steps_describe_the_same_noise():
    # Twice as many steps of half the size: twice the memory in steps,
    # nearly the same sigma.
    assert memory(0.05, 0.5) == pytest.approx(2 * memory(0.05, 1.0), rel=0.03)
    assert sigma_for(1.0, 0.05, 0.5) == pytest.approx(
        sigma_for(1.0, 0.05, 1.0), rel=0.03
    )


def test_the_random_numbers_stay():
    z = np.array([1.0, 2.0])
    wander(z, 0.5, 1.0, 1.0)
    assert z.tolist() == [1, 2]
