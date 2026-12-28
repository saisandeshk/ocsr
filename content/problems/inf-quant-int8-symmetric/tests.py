import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
quantize = _module.quantize
restore = _module.restore
best_limit = _module.best_limit


def test_a_few_values_by_hand():
    q, scale = quantize(np.array([0.0, 1.0, -12.7, 0.26, 12.7]), limit=12.7)
    assert (
        q.tolist() == [0, 10, -127, 3, 127]
        and q.dtype == np.int8
        and scale == pytest.approx(0.1)
    )


def test_values_beyond_the_limit_are_cut_off():
    q, _ = quantize(np.array([200.0, -200.0, 128.0, 1e9]), limit=127.0)
    assert q.tolist() == [127, -127, 127, 127]


def test_fewer_levels_and_any_shape():
    q, scale = quantize(
        np.array([[7.0, -3.2], [0.4, -90.0], [2.6, 1.0]]), limit=7.0, levels=7
    )
    assert q.tolist() == [[7, -3], [0, -7], [3, 1]] and scale == pytest.approx(1)


def test_restoring_gives_the_steps_back():
    got = restore(np.array([[127, -127], [1, 0]], dtype=np.int8), 0.5)
    assert np.allclose(got, [[63.5, -63.5], [0.5, 0]])


def test_nobody_is_off_by_more_than_half_a_step():
    x = np.random.default_rng(0).uniform(-3, 3, size=5000)
    for levels in (127, 7, 1):
        q, scale = quantize(x, 3.0, levels)
        off = np.abs(x - restore(q, scale))
        assert off.max() <= scale / 2 + 1e-12 and np.isclose(
            np.mean(off**2), scale**2 / 12, rtol=0.05
        ), levels


def test_the_best_limit_is_the_one_with_the_smallest_error():
    x = np.random.default_rng(1).normal(size=2000)
    x[7] = -15
    limits = [1.0, 2.0, 3.0, 5.0, 8.0, 15.0]
    for levels in (3, 7, 31, 127):
        errors = [
            np.mean(
                (np.clip(np.round(x * levels / c), -levels, levels) * c / levels - x)
                ** 2
            )
            for c in limits
        ]
        assert best_limit(x, limits, levels) == limits[int(np.argmin(errors))], levels


def test_cutting_pays_if_there_are_enough_other_weights():
    rng, limits = np.random.default_rng(2), [2.5, 14.0]
    for N, want in ((100, 14.0), (5000, 2.5)):
        x = rng.normal(size=N)
        x[0] = 14
        assert best_limit(x, limits, levels=7) == want, N


def test_the_first_of_equally_good_limits():
    assert best_limit(np.zeros(4), [3.0, 1.0, 2.0]) == 3


def test_the_weights_stay_as_they_were():
    x = np.array([1.0, 50.0])
    best_limit(x, [2.0, 4.0])
    assert x.tolist() == [1, 50]
