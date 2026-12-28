from _load import load_solution

mod = load_solution(__file__)
missing, stock = mod.missing, mod.stock


def test_one_kind_is_missing_completely():
    assert dict(missing(["a", "b"], ["a"])) == {"b": 1}


def test_some_pieces_of_a_kind_are_missing():
    assert dict(missing(["screw"] * 12, ["screw"] * 10)) == {"screw": 2}


def test_too_many_pieces_are_not_missing():
    got = missing(["key", "board", "board"], ["key", "key", "lamp", "board"])
    assert dict(got) == {"board": 1}


def test_a_complete_box_misses_nothing():
    assert (
        dict(missing(["a", "b", "a"], ["a", "a", "b"])) == {}
        and dict(missing([], ["a"])) == {}
    )
    assert dict(missing(["a", "a"], [])) == {"a": 2}


def test_the_changes_of_two_days_are_added():
    assert dict(stock({"tea": 5}, {"tea": 2, "milk": 1})) == {"tea": 7, "milk": 1}


def test_debts_and_zeros_stay_in_the_books():
    assert dict(stock({"tea": 5, "milk": 3}, {"tea": -7, "milk": -3})) == {
        "tea": -2,
        "milk": 0,
    }


def test_a_debt_is_paid_back_later():
    # If a sum below 0 were dropped on the way, 10 would be left.
    assert dict(stock({"tea": -4}, {"tea": -1}, {"tea": 10})) == {"tea": 5}


def test_a_single_day_and_none():
    assert (
        dict(stock({"tea": -1, "rice": 0})) == {"tea": -1, "rice": 0}
        and dict(stock()) == {}
    )


def test_lists_and_days_are_not_changed():
    ordered, box, monday, tuesday = ["a", "b"], ["a"], {"tea": 1}, {"tea": 2}
    missing(ordered, box)
    got = stock(monday, tuesday)
    got["tea"] = 99
    assert (ordered, box, monday, tuesday) == (
        ["a", "b"],
        ["a"],
        {"tea": 1},
        {"tea": 2},
    )
    stock(monday)["tea"] = 5
    assert monday == {"tea": 1}
