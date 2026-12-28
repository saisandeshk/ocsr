import numpy as np

from _load import load_solution

_module = load_solution(__file__)
bootstrap_resample = _module.bootstrap_resample
bootstrap_confidence_interval = _module.bootstrap_confidence_interval

RIGHT = np.array([1.0] * 83 + [0.0] * 17)


def test_a_sample_has_the_same_length_and_only_values_from_the_data():
    x = np.array([10.0, 20.0, 30.0, 40.0])
    got = bootstrap_resample(x, np.random.default_rng(0))
    assert got.shape == (4,) and set(got) <= set(x)


def test_the_values_are_put_back():
    x, rng = np.arange(200.0), np.random.default_rng(1)
    different = np.mean(
        [len(np.unique(bootstrap_resample(x, rng))) / 200 for _ in range(50)]
    )
    assert abs(different - 0.632) < 0.02


def test_the_middle_part_of_all_results():
    seen = []

    def count(sample):
        seen.append(sample)
        return len(seen)  # 1, 2, 3, ... 1000

    assert np.allclose(
        bootstrap_confidence_interval(np.arange(5.0), count),
        np.percentile(range(1, 1001), [2.5, 97.5]),
    )
    assert len(seen) == 1000


def test_the_samples_come_from_one_generator():
    x, seen = np.arange(6.0), []
    bootstrap_confidence_interval(
        x, lambda s: seen.append(s.tolist()) or 0.0, n_bootstrap=5, seed=3
    )
    rng = np.random.default_rng(3)
    assert seen == [rng.choice(x, size=6).tolist() for _ in range(5)]


def test_a_seed_gives_the_same_interval_each_time():
    assert bootstrap_confidence_interval(
        RIGHT, np.mean, seed=0
    ) == bootstrap_confidence_interval(RIGHT, np.mean, seed=0)


def test_the_mean_of_right_answers_agrees_with_the_formula():
    # 1.96 times the root of 0.83 * 0.17 / 100 on each side.
    low, high = bootstrap_confidence_interval(RIGHT, np.mean, n_bootstrap=4000, seed=1)
    half = 1.96 * np.sqrt(0.83 * 0.17 / 100)
    assert np.isclose(low, 0.83 - half, atol=0.015) and np.isclose(
        high, 0.83 + half, atol=0.015
    )


def test_more_confidence_needs_a_wider_interval():
    widths = [
        np.subtract(
            *bootstrap_confidence_interval(RIGHT, np.mean, confidence=c, seed=2)[::-1]
        )
        for c in (0.5, 0.8, 0.95, 0.99)
    ]
    assert widths == sorted(widths) and widths[0] > 0


def test_about_95_of_100_intervals_contain_the_truth():
    rng = np.random.default_rng(4)
    hits = 0
    for i in range(200):
        low, high = bootstrap_confidence_interval(
            rng.normal(5, 2, size=40), np.mean, n_bootstrap=200, seed=i
        )
        hits += low <= 5 <= high
    assert 0.88 < hits / 200 < 0.99


def test_any_statistic_goes():
    x = np.array([2.0, 3.0, 3.0, 4.0, 5.0, 5.0, 6.0, 8.0, 12.0, 45.0])
    low, high = bootstrap_confidence_interval(x, lambda s: float(s.max()), seed=0)
    assert high == 45.0 and low >= 5.0


def test_the_result_is_two_floats_and_the_data_stay():
    x = RIGHT.copy()
    got = bootstrap_confidence_interval(x, np.mean, n_bootstrap=20, seed=0)
    assert [type(v) for v in got] == [float, float] and np.array_equal(x, RIGHT)
