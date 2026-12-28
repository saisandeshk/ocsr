import numpy as np

from _load import load_solution

_module = load_solution(__file__)
distillation_loss, distillation_gradient = (
    _module.distillation_loss,
    _module.distillation_gradient,
)


def _random(N=4, C=5, seed=0):
    rng = np.random.default_rng(seed)
    return (
        rng.normal(size=(N, C)) * 3,
        rng.normal(size=(N, C)) * 3,
        rng.integers(0, C, size=N),
    )


def _softmax(x):
    e = np.exp(x)
    return e / e.sum(axis=1, keepdims=True)


def test_the_soft_part_by_hand():
    # At T = 2 the teacher has [3/4, 1/4] and the student [1/2, 1/2].
    # KL = 3/4 log(3/2) + 1/4 log(1/2), times T^2 = 4.
    teacher, student = np.array([[2 * np.log(3), 0.0]]), np.array([[5.0, 5.0]])
    want = 4 * (0.75 * np.log(1.5) + 0.25 * np.log(0.5))
    got = distillation_loss(student, teacher, np.array([0]), T=2.0, alpha=1.0)
    assert isinstance(got, float) and np.isclose(got, want)


def test_the_hard_part_by_hand():
    # Without a temperature: the student gives the label 1 a probability of 3/4.
    student = np.array([[0.0, np.log(3)]])
    got = distillation_loss(
        student, np.array([[9.0, -9.0]]), np.array([1]), T=5.0, alpha=0.0
    )
    assert np.isclose(got, np.log(4 / 3))


def test_the_formula_for_a_batch():
    student, teacher, labels = _random()
    p, q = _softmax(teacher / 3), _softmax(student / 3)
    soft = np.mean([np.sum(p[n] * np.log(p[n] / q[n])) for n in range(4)])
    hard = np.mean([-np.log(_softmax(student)[n, labels[n]]) for n in range(4)])
    assert np.isclose(
        distillation_loss(student, teacher, labels, 3.0, 0.3),
        0.3 * 9 * soft + 0.7 * hard,
    )


def test_the_teacher_comes_first_in_the_divergence():
    student, teacher, labels = _random(seed=1)
    assert not np.isclose(
        distillation_loss(student, teacher, labels, 2.0, 1.0),
        distillation_loss(teacher, student, labels, 2.0, 1.0),
    )


def test_a_perfect_copy_has_no_soft_loss():
    student, _, labels = _random(seed=2)
    shifted = student + np.array([[1.0], [-2.0], [30.0], [0.0]])
    assert np.isclose(distillation_loss(student, shifted, labels, 2.0, 1.0), 0)
    assert np.allclose(distillation_gradient(student, shifted, labels, 2.0, 1.0), 0)


def test_the_gradient_by_finite_differences():
    student, teacher, labels = _random(seed=3)
    for T, alpha in ((1.0, 1.0), (4.0, 1.0), (2.0, 0.3), (3.0, 0.0)):
        got = distillation_gradient(student, teacher, labels, T, alpha)
        assert got.shape == (4, 5)
        for i in np.ndindex(4, 5):
            keep, values = student[i], []
            for step in (1e-5, -1e-5):
                student[i] = keep + step
                values.append(distillation_loss(student, teacher, labels, T, alpha))
            student[i] = keep
            assert np.isclose(got[i], (values[0] - values[1]) / 2e-5, atol=1e-7)


def test_a_high_temperature_compares_the_logits():
    # T^2 KL has the gradient (s - t) / C for centered logits, whatever the temperature.
    student, teacher, labels = _random(N=1, seed=4)
    difference = (student - student.mean()) - (teacher - teacher.mean())
    for T in (1e3, 1e4):
        assert np.allclose(
            distillation_gradient(student, teacher, labels, T, 1.0),
            difference / 5,
            atol=0.02,
        )


def test_the_defaults_are_two_and_a_half():
    student, teacher, labels = _random(seed=5)
    assert distillation_loss(student, teacher, labels) == distillation_loss(
        student, teacher, labels, 2.0, 0.5
    )
    assert np.array_equal(
        distillation_gradient(student, teacher, labels),
        distillation_gradient(student, teacher, labels, 2.0, 0.5),
    )


def test_huge_logits_and_unchanged_arguments():
    # At T = 1 the teacher is certain, and the student is certain of something else:
    # 2000 per example.
    teacher, student = np.array([[2000.0, 0.0]]), np.array([[-2000.0, 0.0]])
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        assert np.isclose(
            distillation_loss(student, teacher, np.array([1]), 1.0, 1.0), 2000
        )
        assert np.allclose(
            distillation_gradient(student, teacher, np.array([1]), 1.0, 1.0), [[-1, 1]]
        )
    assert teacher.tolist() == [[2000, 0]] and student.tolist() == [[-2000, 0]]
