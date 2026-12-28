from _load import load_solution

mod = load_solution(__file__)
divide, verdict = mod.divide, mod.verdict


def cases(kinds):
    return [{"id": f"{k}{i}", "kind": k} for i, k in enumerate(kinds)]


def test_each_kind_is_divided_by_itself():
    assert divide(cases("aabbbbaa"), 0.5) == (
        ["a0", "a1", "b2", "b3"],
        ["b4", "b5", "a6", "a7"],
    )


def test_odd_numbers_are_rounded_down():
    assert divide(cases("aaabc"), 0.5) == (["a0"], ["a1", "a2", "b3", "c4"])


def test_all_and_nothing():
    c = cases("abba")
    assert divide(c, 1) == ([x["id"] for x in c], []) and divide(c, 0) == (
        [],
        [x["id"] for x in c],
    )
    assert divide([], 0.5) == ([], [])


def test_other_shares_than_one_half():
    train, held = divide(cases("abababab"), 0.75)
    assert train == ["a0", "b1", "a2", "b3", "a4", "b5"] and held == ["a6", "b7"]


def test_learned_by_heart_only():
    before = {1: False, 2: False, 3: False, 4: False, 5: True}
    after = {1: True, 2: True, 3: False, 4: False, 5: True}
    assert verdict(before, after, {1, 2}) == {
        "by heart": 1.0,
        "learned": 0.0,
        "forgotten": 0.0,
    }


def test_what_worked_before_can_break():
    before = {"a": True, "b": True, "c": True, "d": True, "e": False, "f": False}
    after = {"a": True, "b": False, "c": False, "d": False, "e": True, "f": False}
    assert verdict(before, after, {"e"}) == {
        "by heart": 1.0,
        "learned": 0.0,
        "forgotten": 0.75,
    }


def test_nothing_to_count_is_none():
    assert verdict({1: True}, {1: True}, set()) == {
        "by heart": None,
        "learned": None,
        "forgotten": 0.0,
    }
    assert verdict({1: False}, {1: False}, {1}) == {
        "by heart": 0.0,
        "learned": None,
        "forgotten": None,
    }


def test_a_trained_case_that_was_right_is_no_failure():
    got = verdict({1: True, 2: True, 3: False}, {1: False, 2: True, 3: True}, {1, 3})
    assert got == {"by heart": 1.0, "learned": None, "forgotten": 0.5}
