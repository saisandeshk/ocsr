import pytest
from _load import load_solution

History = load_solution(__file__).History


def filled(**series):
    history = History()
    for name, values in series.items():
        for value in values:
            history.log(name, value)
    return history


def test_the_last_value():
    assert filled(loss=[0.9, 0.4, 0.6]).last("loss") == 0.6


def test_the_best_value_and_its_step():
    history = filled(loss=[0.9, 0.4, 0.6], accuracy=[0.5, 0.8, 0.7])
    assert history.best("loss") == (1, 0.4) and history.best(
        "accuracy", mode="max"
    ) == (1, 0.8)


def test_the_first_of_equally_good_ones():
    history = filled(x=[3, 1, 1, 3])
    assert history.best("x") == (1, 1) and history.best("x", "max") == (0, 3)


def test_two_histories_know_nothing_about_each_other():
    a, b = History(), History()
    a.log("loss", 1.0)
    assert b.names() == [] and a.names() == ["loss"]
    b.log("loss", 2.0)
    assert a.last("loss") == 1.0 and History().names() == []


def test_the_names_in_the_order_in_which_they_came_up():
    history = History()
    for name in ("loss", "accuracy", "loss", "rate"):
        history.log(name, 0)
    assert history.names() == ["loss", "accuracy", "rate"]


def test_a_name_without_values():
    history = History()
    for ask in (history.last, history.best):
        with pytest.raises(KeyError):
            ask("loss")
    assert history.names() == []


def test_an_unknown_mode():
    with pytest.raises(ValueError):
        filled(x=[1]).best("x", mode="largest")


def test_the_list_of_names_belongs_to_the_caller():
    history = filled(x=[1])
    history.names().append("y")
    assert history.names() == ["x"]


def test_values_of_0_and_below():
    assert filled(x=[0, -2, 5]).best("x") == (1, -2) and filled(x=[0]).last("x") == 0
