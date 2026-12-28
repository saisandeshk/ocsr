import numpy as np
import pytest

from _load import load_solution

WeightAverage = load_solution(__file__).WeightAverage


def after(decay, values):
    """The average after a run of single numbers."""
    mean = WeightAverage(decay)
    for v in values:
        mean.update([np.array([float(v)])])
    return mean.average()[0][0]


def test_the_first_weights_are_taken_as_they_are():
    assert after(0.999, [5.0]) == 5


def test_at_first_it_is_a_plain_mean():
    values = np.random.default_rng(0).normal(size=100)
    for n in (2, 3, 10, 100):
        assert np.isclose(after(0.99, values[:n]), values[:n].mean())


def test_later_the_decay_takes_over():
    # Decay 0.5: 4, then the mean of 4 and 8, then halfway to 2, then halfway to 0.
    assert np.allclose(
        [after(0.5, [4, 8, 2, 0][:n]) for n in (1, 2, 3, 4)], [4, 6, 4, 2]
    )


def test_a_long_run_agrees_with_weights_that_fade():
    values, d = np.random.default_rng(1).normal(size=60), 0.9
    # The first ten are averaged evenly.
    # From then on, everything old fades by d with each update.
    want = d**50 * values[:10].mean() + sum(
        (1 - d) * d ** (59 - i) * values[i] for i in range(10, 60)
    )
    assert np.isclose(after(d, values), want)


def test_the_start_is_not_remembered_for_too_long():
    assert abs(after(0.999, [1000.0] + [0.0] * 999)) < 1.01


def test_every_array_has_its_own_mean():
    rng = np.random.default_rng(2)
    runs = [[rng.normal(size=(2, 3)), rng.normal(size=4)] for _ in range(5)]
    mean = WeightAverage(0.99)
    for weights in runs:
        mean.update(weights)
    got = mean.average()
    assert len(got) == 2
    assert np.allclose(got[0], np.mean([w[0] for w in runs], axis=0))
    assert np.allclose(got[1], np.mean([w[1] for w in runs], axis=0))


def test_an_optimizer_that_works_in_place_does_no_harm():
    w, mean = np.array([2.0, 4.0]), WeightAverage(0.9)
    mean.update([w])
    w -= 2
    assert mean.average()[0].tolist() == [2, 4]
    mean.update([w])
    w[:] = 100
    assert mean.average()[0].tolist() == [1, 3] and w.tolist() == [100, 100]


def test_the_caller_may_change_what_was_returned():
    mean = WeightAverage(0.9)
    mean.update([np.array([1.0])])
    mean.average()[0][:] = 50
    assert mean.average()[0].tolist() == [1]


def test_the_noise_that_is_left_agrees_with_the_formula():
    rng, w, means = (
        np.random.default_rng(3),
        np.zeros(4000),
        {d: WeightAverage(d) for d in (0.5, 0.95)},
    )
    for _ in range(300):
        w = 0.8 * w + rng.normal(size=4000)
        for mean in means.values():
            mean.update([w])
    for d, mean in means.items():
        left = (1 - d) / (1 + d) * (1 + 0.8 * d) / (1 - 0.8 * d)
        assert np.isclose(mean.average()[0].var() * (1 - 0.8**2), left, rtol=0.08)


def test_without_any_update_there_is_no_average():
    with pytest.raises(ValueError):
        WeightAverage(0.9).average()
