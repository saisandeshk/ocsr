import numpy as np

from _load import load_solution

best_estimate = load_solution(__file__).best_estimate


def test_equally_good_scales_give_the_mean():
    mean, sd = best_estimate(np.array([1.0, 2.0, 6.0, 7.0]), np.full(4, 3.0))
    assert np.isclose(mean, 4) and np.isclose(sd, 1.5)
    assert isinstance(mean, float) and isinstance(sd, float)


def test_twice_as_precise_counts_four_times():
    # Weights 1 and 4: (10 + 4 * 20) / 5.
    mean, sd = best_estimate(np.array([10.0, 20.0]), np.array([1.0, 0.5]))
    assert np.isclose(mean, 18) and np.isclose(sd, 5**-0.5)


def test_a_single_measurement_is_the_answer():
    assert np.allclose(best_estimate(np.array([7.0]), np.array([0.3])), (7, 0.3))


def test_no_other_value_is_more_likely():
    rng = np.random.default_rng(0)
    x, sds = rng.normal(size=6), rng.uniform(0.1, 3, size=6)
    score = lambda mu: -np.sum((x - mu) ** 2 / (2 * sds**2))
    best = best_estimate(x, sds)[0]
    for step in (-0.1, -0.001, 0.001, 0.1):
        assert score(best) > score(best + step)


def test_step_by_step_gives_the_same():
    x, sds = np.array([5.0, 9.0, 6.0]), np.array([1.0, 2.0, 0.7])
    now = best_estimate(x[:2], sds[:2])
    now = best_estimate(np.array([now[0], x[2]]), np.array([now[1], sds[2]]))
    assert np.allclose(now, best_estimate(x, sds))


def test_the_error_of_many_estimates_is_as_promised():
    rng, sds = np.random.default_rng(1), np.array([1.0, 3.0, 0.5])
    got = np.array(
        [best_estimate(50 + rng.normal(size=3) * sds, sds) for _ in range(4000)]
    )
    assert np.isclose(got[:, 0].mean(), 50, atol=0.05)
    assert np.isclose(got[:, 0].std(), got[0, 1], rtol=0.05)


def test_whole_numbers_and_unchanged_inputs():
    x, sds = np.array([10, 20]), np.array([2, 1])
    assert np.isclose(best_estimate(x, sds)[0], 18)
    assert x.tolist() == [10, 20] and sds.tolist() == [2, 1]
