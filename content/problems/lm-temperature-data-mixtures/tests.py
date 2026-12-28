import numpy as np
import pytest
from solution import plan, shares


def test_temperature_one_keeps_the_sizes():
    np.testing.assert_allclose(shares(np.array([6, 3, 1]), 1.0), [0.6, 0.3, 0.1])


def test_temperature_two_takes_the_roots():
    np.testing.assert_allclose(shares(np.array([100, 1]), 2.0), [10 / 11, 1 / 11])


def test_a_high_temperature_makes_all_shares_alike():
    np.testing.assert_allclose(
        shares(np.array([10**12, 10**6, 1]), 1e6), 1 / 3, atol=1e-4
    )


def test_without_reaching_the_limit_the_plan_follows_the_shares():
    sizes = np.array([400.0, 100.0])
    np.testing.assert_allclose(plan(sizes, 2.0, total=300, most=5), [200, 100])


def test_a_source_at_its_limit_gives_the_rest_to_the_others():
    # Shares of a third each would be 100. The last one can give 20.
    tokens = plan(np.array([1000.0, 1000.0, 10.0]), 1e9, total=300, most=2)
    np.testing.assert_allclose(tokens, [140, 140, 20], rtol=1e-6)


def test_the_rest_can_push_another_one_over_the_limit():
    # First 100 each: the last is cut to 30, then 135 each: the second is cut to 120.
    tokens = plan(np.array([1000.0, 40.0, 10.0]), 1e9, total=300, most=3)
    np.testing.assert_allclose(tokens, [150, 120, 30], rtol=1e-6)


def test_the_plan_keeps_total_limit_and_proportion():
    rng = np.random.default_rng(0)
    for _ in range(50):
        sizes = 10 ** rng.uniform(0, 4, size=6)
        most, temperature = rng.uniform(1, 9), rng.uniform(1, 6)
        total = rng.uniform(0.1, 0.99) * most * sizes.sum()
        tokens = plan(sizes, temperature, total, most)
        assert tokens.sum() == pytest.approx(total)
        assert (tokens <= most * sizes * (1 + 1e-9)).all()
        free = tokens < most * sizes * (1 - 1e-9)
        ratio = tokens[free] / sizes[free] ** (1 / temperature)
        np.testing.assert_allclose(ratio, ratio[:1].repeat(len(ratio)))


def test_everything_can_be_read_to_the_limit():
    sizes = np.array([5.0, 1.0])
    np.testing.assert_allclose(plan(sizes, 3.0, total=12.0, most=2), [10, 2])


def test_more_tokens_than_there_are_is_an_error():
    with pytest.raises(ValueError):
        plan(np.array([5, 1]), 1.0, total=13, most=2)


def test_the_sizes_are_not_changed():
    sizes = np.array([8, 2])
    plan(sizes, 2.0, 10, 3)
    assert sizes.tolist() == [8, 2]
