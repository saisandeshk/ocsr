import math

import pytest
from _load import load_solution

_module = load_solution(__file__)
Mean, Accuracy, MeanAbsoluteError = (
    _module.Mean,
    _module.Accuracy,
    _module.MeanAbsoluteError,
)
evaluate = _module.evaluate


def test_the_share_of_right_predictions():
    measure = Accuracy()
    measure.update([1, 0, 1, 1], [1, 1, 1, 0])
    assert measure.value() == 0.5


def test_how_far_off_on_average():
    measure = MeanAbsoluteError()
    measure.update([1.0, 5.0], [2.0, 2.0])
    assert measure.value() == 2.0


def test_examples_count_and_not_batches():
    measure = Accuracy()
    measure.update([1, 1, 1], [1, 1, 0])
    measure.update([1], [1])
    assert measure.value() == 0.75


def test_one_can_ask_in_between():
    measure = Accuracy()
    measure.update([1], [1])
    assert measure.value() == 1.0
    measure.update([1], [0])
    assert measure.value() == 0.5


def test_without_an_example():
    assert math.isnan(Accuracy().value())


def test_the_children_say_only_what_an_example_counts():
    for child in (Accuracy, MeanAbsoluteError):
        assert issubclass(child, Mean) and "score" in vars(child)
        assert "update" not in vars(child) and "value" not in vars(child)


def test_a_new_measure_is_one_method():
    class Longer(Mean):
        def score(self, prediction, target):
            return len(prediction) > len(target)

    assert evaluate({"longer": Longer()}, [(["ab", "c"], ["a", "c"])]) == {
        "longer": 0.5
    }


def test_the_base_alone_says_nothing():
    with pytest.raises(NotImplementedError):
        Mean().update([1], [1])


def test_two_measures_keep_their_own_numbers():
    a, b = Accuracy(), Accuracy()
    a.update([1], [1])
    assert math.isnan(b.value()) and a.value() == 1.0


def test_all_measures_see_all_batches():
    batches = (pair for pair in [([1, 2, 3], [1, 2, 5]), ([4], [4])])
    got = evaluate({"right": Accuracy(), "off": MeanAbsoluteError()}, batches)
    assert got == {"right": 0.75, "off": 0.5}


def test_a_stranger_with_the_same_methods_fits_too():
    class Batches:
        def __init__(self):
            self.n = 0

        def update(self, predictions, targets):
            self.n += 1

        def value(self):
            return self.n

    assert evaluate({"batches": Batches()}, [([1], [1]), ([], [])]) == {"batches": 2}
