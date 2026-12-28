import numpy as np

from _load import load_solution

_module = load_solution(__file__)
total_per_student = _module.total_per_student
hardest_question = _module.hardest_question
best_exam = _module.best_exam
relative = _module.relative

SMALL = np.array([[[4, 2, 0], [5, 5, 1]], [[2, 2, 2], [1, 3, 1]]])


def test_the_points_of_each_student():
    assert total_per_student(SMALL).tolist() == [17, 11]


def test_the_question_with_the_lowest_mean():
    assert hardest_question(SMALL) == (0, 2)
    assert all(type(n) is int for n in hardest_question(SMALL))


def test_the_first_of_equally_hard_questions():
    points = np.ones((2, 3, 2))
    points[:, 1, 0] = points[:, 2, 1] = 0
    assert hardest_question(points) == (1, 0)


def test_the_best_exam_of_each_student():
    assert best_exam(SMALL).tolist() == [1, 0]
    assert best_exam(np.ones((3, 2, 2))).tolist() == [0, 0, 0]


def test_the_points_compared_with_the_others():
    got = relative(SMALL)
    assert np.allclose(got[0], [[1, 0, -1], [2, 1, 0]]) and np.allclose(
        got.sum(axis=0), 0
    )


def test_three_equal_lengths_hide_a_wrong_axis():
    rng = np.random.default_rng(0)
    points = rng.integers(0, 10, size=(4, 4, 4))
    totals = [
        [sum(points[s, e, q] for q in range(4)) for e in range(4)] for s in range(4)
    ]
    assert total_per_student(points).tolist() == [sum(t) for t in totals]
    assert best_exam(points).tolist() == [t.index(max(t)) for t in totals]
    means = [
        [sum(points[s, e, q] for s in range(4)) / 4 for q in range(4)] for e in range(4)
    ]
    assert hardest_question(points) == min(
        ((e, q) for e in range(4) for q in range(4)), key=lambda p: means[p[0]][p[1]]
    )
    assert np.allclose(relative(points)[2], points[2] - np.array(means))


def test_a_single_student():
    one = SMALL[:1]
    assert (
        total_per_student(one).tolist() == [17]
        and np.allclose(relative(one), 0)
        and best_exam(one).tolist() == [1]
    )


def test_the_points_are_left_as_they_were():
    points = SMALL.copy()
    relative(points)
    assert np.array_equal(points, SMALL)
