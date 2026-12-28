import numpy as np
import pytest
from solution import distillation_gradient, distillation_loss

rng = np.random.default_rng(0)
STUDENT, TEACHER, LABELS = (
    rng.normal(size=(5, 4)),
    3 * rng.normal(size=(5, 4)),
    np.array([0, 3, 1, 1, 2]),
)


def test_with_labels_alone_it_is_the_cross_entropy():
    student = np.log(np.array([[0.5, 0.25, 0.25], [0.1, 0.1, 0.8]]))
    loss = distillation_loss(
        student, np.zeros((2, 3)), np.array([0, 1]), T=3.0, alpha=0.0
    )
    assert loss == pytest.approx(-(np.log(0.5) + np.log(0.1)) / 2)


def test_a_student_that_copies_the_teacher_has_nothing_to_learn_from_it():
    assert distillation_loss(TEACHER + 7, TEACHER, LABELS, 2.0, 1.0) == pytest.approx(
        0.0, abs=1e-12
    )
    np.testing.assert_allclose(
        distillation_gradient(TEACHER + 7, TEACHER, LABELS, 2.0, 1.0), 0, atol=1e-12
    )


def test_the_teacher_part_by_hand():
    # Teacher 0.75 and 0.25 at the temperature 2, student one half each
    teacher = 2 * np.log(np.array([[0.75, 0.25]]))
    want = 4 * (0.75 * np.log(1.5) + 0.25 * np.log(0.5))
    assert distillation_loss(
        np.zeros((1, 2)), teacher, np.array([1]), 2.0, 1.0
    ) == pytest.approx(want)


def test_both_parts_are_weighted_with_alpha():
    soft = distillation_loss(STUDENT, TEACHER, LABELS, 2.0, 1.0)
    hard = distillation_loss(STUDENT, TEACHER, LABELS, 2.0, 0.0)
    assert distillation_loss(STUDENT, TEACHER, LABELS, 2.0, 0.3) == pytest.approx(
        0.3 * soft + 0.7 * hard
    )


def test_the_gradient_agrees_with_small_steps():
    for T, alpha in ((1.0, 1.0), (3.0, 0.5), (0.5, 0.9), (4.0, 0.0)):
        want = np.empty_like(STUDENT)
        for i in np.ndindex(*STUDENT.shape):
            step = np.zeros_like(STUDENT)
            step[i] = 1e-6
            up, down = (
                distillation_loss(STUDENT + s, TEACHER, LABELS, T, alpha)
                for s in (step, -step)
            )
            want[i] = (up - down) / 2e-6
        np.testing.assert_allclose(
            distillation_gradient(STUDENT, TEACHER, LABELS, T, alpha), want, atol=1e-7
        )


def test_a_high_temperature_compares_the_scores_themselves():
    student, teacher = (z - z.mean(axis=1, keepdims=True) for z in (STUDENT, TEACHER))
    g = distillation_gradient(student, teacher, LABELS, 1e4, 1.0)
    np.testing.assert_allclose(g, (student - teacher) / 4 / 5, atol=1e-3)


def test_scores_far_apart_give_finite_numbers():
    teacher = np.array([[1000.0, 0.0, -1000.0]])
    assert distillation_loss(
        np.zeros((1, 3)), teacher, np.array([0]), 1.0, 1.0
    ) == pytest.approx(np.log(3))
    assert np.isfinite(
        distillation_gradient(-teacher, teacher, np.array([0]), 1.0, 0.5)
    ).all()


def test_nothing_that_is_passed_in_changes():
    before = STUDENT.copy(), TEACHER.copy(), LABELS.copy()
    distillation_gradient(STUDENT, TEACHER, LABELS, 2.0, 0.5)
    for now, then in zip((STUDENT, TEACHER, LABELS), before):
        np.testing.assert_array_equal(now, then)
