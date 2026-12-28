import numpy as np

from _load import load_solution

_module = load_solution(__file__)
f1_metric = _module.f1_metric
optimize_threshold = _module.optimize_threshold


def test_f1_by_hand():
    # One hit, one false alarm, one miss.
    assert np.isclose(f1_metric(np.array([1, 1, 0, 0]), np.array([1, 0, 0, 1])), 0.5)


def test_the_line_between_two_groups():
    got = optimize_threshold(np.array([0, 1, 0, 1]), np.array([0.1, 0.9, 0.2, 0.8]))
    assert got == (0.8, 1.0)


def test_a_score_exactly_on_the_line_counts():
    asked = []

    def hits(labels, predictions):
        asked.append(predictions.tolist())
        return 0.0

    optimize_threshold(np.array([0, 1, 1]), np.array([0.3, 0.7, 0.5]), hits)
    assert asked == [[1, 1, 1], [0, 1, 1], [0, 1, 0]]


def test_scores_that_are_all_low():
    labels, scores = (
        np.array([0] * 8 + [1] * 2),
        np.array([0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.2, 0.15, 0.3]),
    )
    threshold, value = optimize_threshold(labels, scores)
    assert threshold == 0.15 and np.isclose(value, 0.8)


def test_another_measure_gives_another_line():
    labels, scores = np.array([0, 0, 0, 1]), np.array([0.1, 0.3, 0.6, 0.4])
    assert optimize_threshold(labels, scores)[0] == 0.4
    assert optimize_threshold(labels, scores, lambda y, p: float(p.sum() == 1)) == (
        0.6,
        1.0,
    )


def test_a_measure_that_is_always_negative():
    labels, scores = np.array([0, 1, 0, 1]), np.array([0.1, 0.2, 0.3, 0.4])

    def minus_cost(y, p):
        return -float(((y == 0) & (p == 1)).sum() + 5 * ((y == 1) & (p == 0)).sum())

    assert optimize_threshold(labels, scores, minus_cost) == (0.2, -1.0)


def test_of_equal_values_the_lowest_line():
    assert optimize_threshold(
        np.array([0, 1]), np.array([0.2, 0.6]), lambda y, p: 7.0
    ) == (0.2, 7.0)


def test_the_result_is_two_floats_and_nothing_is_changed():
    y, s = np.array([0, 1, 1]), np.array([3, 5, 4])
    assert [type(v) for v in optimize_threshold(y, s)] == [float, float]
    assert np.array_equal(y, [0, 1, 1]) and np.array_equal(s, [3, 5, 4])
