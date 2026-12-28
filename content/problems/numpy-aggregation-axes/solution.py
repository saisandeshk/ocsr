import numpy as np


def total_per_student(points: np.ndarray) -> np.ndarray:
    """All points of each student. points: (S, E, Q). Returns (S,)."""
    return points.sum(axis=(1, 2))


def hardest_question(points: np.ndarray) -> tuple[int, int]:
    """The exam and the question with the lowest mean over all students."""
    means = points.mean(axis=0)  # (E, Q)
    exam, question = np.unravel_index(means.argmin(), means.shape)
    return int(exam), int(question)


def best_exam(points: np.ndarray) -> np.ndarray:
    """For each student the number of the exam with the most points. Returns (S,)."""
    return points.sum(axis=2).argmax(axis=1)


def relative(points: np.ndarray) -> np.ndarray:
    """The points minus the mean of the question over all students.

    Returns (S, E, Q).
    """
    return points - points.mean(axis=0)
