import numpy as np

from _load import load_solution

_module = load_solution(__file__)
build_histogram = _module.build_histogram
find_best_split_histogram = _module.find_best_split_histogram
information_gain = load_solution("decision-trees-information-gain").information_gain

X = np.array([[0.0], [1.0], [2.0], [3.0], [4.0], [6.0], [8.0], [10.0]])
Y = np.array([0, 0, 0, 0, 1, 1, 1, 1])


def slow(X, y, n_bins):
    """A mask and information_gain for each border."""
    best = None
    for j in range(X.shape[1]):
        for t in np.linspace(X[:, j].min(), X[:, j].max(), n_bins + 1)[1:-1]:
            left = X[:, j] <= t
            gain = (
                information_gain(y, y[left], y[~left]) if 0 < left.sum() < len(y) else 0
            )
            if gain > (best[2] if best else 0) + 1e-12:
                best = (j, float(t), gain)
    return best


def test_four_bins_have_five_borders():
    assert np.allclose(
        build_histogram(np.array([10.0, 3.0, 0.0]), 4), [0, 2.5, 5, 7.5, 10]
    )


def test_the_borders_run_from_the_smallest_to_the_largest():
    got = build_histogram(np.array([-3.0, 7.0, 1.0, 2.0]), 5)
    assert np.allclose(got, [-3, -1, 1, 3, 5, 7])


def test_only_borders_between_bins_are_tried():
    # At 2.5 the groups are 3 and 5 rows. At 5 they are 5 and 3, and just as mixed.
    feature, threshold, gain = find_best_split_histogram(X, Y, 4)
    assert (feature, threshold) == (0, 2.5)
    assert np.isclose(gain, 0.5 - 5 / 8 * (1 - (1 / 5) ** 2 - (4 / 5) ** 2))


def test_with_more_bins_the_border_is_found():
    feature, threshold, gain = find_best_split_histogram(X, Y, 20)
    assert feature == 0 and 3 <= threshold < 4 and np.isclose(gain, 0.5)


def test_a_value_on_a_border_goes_left():
    # The only border is at 1, and the row with a 1 belongs to the left.
    got = find_best_split_histogram(
        np.array([[0.0], [1.0], [2.0]]), np.array([0, 0, 1]), 2
    )
    assert got[:2] == (0, 1.0) and np.isclose(got[2], 4 / 9)


def test_the_feature_that_says_more_is_taken():
    noise = np.array([3.0, 1.0, 4.0, 1.0, 5.0, 9.0, 2.0, 6.0])
    got = find_best_split_histogram(np.column_stack([noise, X[:, 0]]), Y, 20)
    assert got[0] == 1 and np.isclose(got[2], 0.5)


def test_no_question_gains_anything():
    assert find_best_split_histogram(X, np.ones(8, dtype=int), 4) is None
    assert find_best_split_histogram(np.full((8, 2), 3.0), Y, 4) is None
    assert find_best_split_histogram(X, Y, 1) is None


def test_an_outlier_hides_all_the_others():
    # Nine borders, and all of them lie between 8 and the outlier.
    far = np.append(X[:7], [[1000.0]], axis=0)
    _, threshold, gain = find_best_split_histogram(far, Y, 10)
    assert threshold > 8 and gain < 0.1


def test_it_finds_what_the_slow_way_finds():
    rng = np.random.default_rng(0)
    for n_bins in (2, 7, 32):
        for _ in range(20):
            n = rng.integers(3, 60)
            A = rng.normal(size=(n, 3))
            y = rng.integers(0, 3, size=n) * 5 - 2  # the labels -2, 3 and 8
            got, want = find_best_split_histogram(A, y, n_bins), slow(A, y, n_bins)
            assert (got is None) == (want is None)
            if want:
                assert (
                    got[0] == want[0]
                    and np.isclose(got[1], want[1])
                    and np.isclose(got[2], want[2])
                )
