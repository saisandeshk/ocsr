import numpy as np
import pytest
from sklearn.metrics import accuracy_score, balanced_accuracy_score

from _load import load_solution

mod = load_solution(__file__)
recalls, accuracy_in, balanced_accuracy = (
    mod.recalls,
    mod.accuracy_in,
    mod.balanced_accuracy,
)


def test_each_class_is_counted_by_itself():
    r = recalls(np.array([1, 0, 1, 2, 1, 1]), np.array([1, 1, 0, 2, 1, 2]))
    assert r == {0: 0.0, 1: 0.5, 2: 1.0} and list(r) == [0, 1, 2]


def test_a_class_that_was_only_predicted_does_not_count():
    r = recalls(np.array(["a", "a"]), np.array(["a", "z"]))
    assert (
        r == {"a": 0.5}
        and balanced_accuracy(np.array(["a", "a"]), np.array(["a", "z"])) == 0.5
    )


def test_always_the_same_answer_is_worth_a_guess():
    y = np.array([0] * 990 + [1] * 9 + [2])
    for c in (0, 1, 2):
        assert balanced_accuracy(y, np.full(1000, c)) == pytest.approx(1 / 3)


def test_the_own_mixture_gives_the_usual_accuracy():
    rng = np.random.default_rng(1)
    y, p = rng.integers(0, 4, 300), rng.integers(0, 4, 300)
    shares = {c: float(np.mean(y == c)) for c in range(4)}
    assert accuracy_in(recalls(y, p), shares) == pytest.approx(accuracy_score(y, p))


def test_other_people_give_another_accuracy():
    assert accuracy_in(
        {"ill": 0.0, "well": 1.0}, {"ill": 0.3, "well": 0.7}
    ) == pytest.approx(0.7)
    assert accuracy_in({"ill": 0.8, "well": 0.5}, {"ill": 1.0}) == pytest.approx(0.8)


def test_the_balanced_one_is_that_of_equal_shares():
    y, p = np.array([0, 0, 0, 0, 1, 1, 2]), np.array([0, 0, 0, 1, 1, 2, 0])
    third = 1 / 3
    assert (
        balanced_accuracy(y, p)
        == pytest.approx(accuracy_in(recalls(y, p), {0: third, 1: third, 2: third}))
        == pytest.approx(1.25 / 3)
    )


def test_it_agrees_with_scikit_learn():
    rng = np.random.default_rng(2)
    y = rng.choice(5, 400, p=[0.6, 0.2, 0.1, 0.06, 0.04])
    p = np.where(rng.random(400) < 0.7, y, rng.integers(0, 5, 400))
    assert balanced_accuracy(y, p) == pytest.approx(balanced_accuracy_score(y, p))
