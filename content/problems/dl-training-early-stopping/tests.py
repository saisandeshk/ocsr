import numpy as np

from _load import load_solution

_module = load_solution(__file__)
EarlyStopping = _module.EarlyStopping


def answers(stopper, losses):
    """What step returns for these losses, one after the other."""
    return [stopper.step(loss) for loss in losses]


def test_before_the_first_epoch():
    stopper = EarlyStopping()
    assert (
        stopper.best_loss,
        stopper.best_state,
        stopper.counter,
        stopper.should_stop,
    ) == (np.inf, None, 0, False)


def test_a_falling_loss_never_stops():
    stopper = EarlyStopping(patience=1)
    assert answers(stopper, [5.0, 4.0, 3.0, 2.0]) == [False] * 4
    assert stopper.best_loss == 2.0
    assert stopper.counter == 0


def test_it_stops_when_the_patience_is_used_up():
    stopper = EarlyStopping(patience=3)
    assert answers(stopper, [5.0, 5.5, 5.2, 5.1]) == [False, False, False, True]
    assert stopper.best_loss == 5.0


def test_an_improvement_starts_the_count_again():
    stopper = EarlyStopping(patience=2)
    assert answers(stopper, [5.0, 6.0, 4.0, 6.0]) == [False] * 4
    assert stopper.counter == 1


def test_the_same_loss_is_no_improvement():
    assert answers(EarlyStopping(patience=2), [5.0, 5.0, 5.0]) == [False, False, True]


def test_an_improvement_has_to_exceed_min_delta():
    # 4.75 and 4.5 are not lower than 5 by more than 0.5, and 4.25 is.
    stopper = EarlyStopping(patience=5, min_delta=0.5)
    answers(stopper, [5.0, 4.75, 4.5])
    assert (stopper.best_loss, stopper.counter) == (5.0, 2)
    stopper.step(4.25)
    assert (stopper.best_loss, stopper.counter) == (4.25, 0)


def test_once_stopped_it_stays_stopped():
    assert answers(EarlyStopping(patience=1), [5.0, 6.0, 1.0]) == [False, True, True]


def test_the_weights_belong_to_the_best_epoch():
    stopper = EarlyStopping()
    for loss, state in [(5.0, "a"), (3.0, "b"), (4.0, "c")]:
        stopper.step(loss, state)
    assert stopper.best_state == "b"


def test_later_training_does_not_change_the_best_weights():
    stopper = EarlyStopping()
    weights = {"layer": {"w": np.array([1.0, 2.0])}, "biases": [np.array([3.0])]}
    stopper.step(1.0, weights)
    weights["layer"]["w"] -= 10.0
    weights["biases"][0] -= 10.0
    stopper.step(2.0, weights)
    assert np.array_equal(stopper.best_state["layer"]["w"], [1, 2])
    assert np.array_equal(stopper.best_state["biases"][0], [3])


def test_the_weights_of_the_training_stay_as_they_were():
    weights = {"w": np.array([1.0])}
    stopper = EarlyStopping()
    stopper.step(1.0, weights)
    stopper.best_state["w"] += 5.0
    assert weights["w"][0] == 1.0


def test_nan_is_never_an_improvement():
    stopper = EarlyStopping(patience=2)
    assert answers(stopper, [np.nan, 3.0, np.nan]) == [False] * 3
    assert (stopper.best_loss, stopper.counter) == (3.0, 1)
    assert stopper.step(np.nan) is True
