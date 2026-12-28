from _load import load_solution

gate = load_solution(__file__).gate


def cases(*groups):
    """groups: (name, rows, right by the old one, right by the new one).

    The right ones stand first.
    """
    rows, truth, old, new = [], [], [], []
    for name, n, a, b in groups:
        rows += [{"group": name}] * n
        truth += ["yes"] * n
        old += ["yes"] * a + ["no"] * (n - a)
        new += ["yes"] * b + ["no"] * (n - b)
    slices = {name: lambda r, name=name: r["group"] == name for name, *_ in groups}
    return rows, truth, old, new, slices


def test_a_better_model_may_go_out():
    assert gate(*cases(("a", 10, 5, 6), ("b", 10, 5, 5)), allowed=0) == []


def test_a_worse_average_is_the_first_reason():
    assert gate(*cases(("a", 10, 9, 5)), allowed=0.5) == [("all", 0.9, 0.5)]


def test_a_group_that_loses_behind_a_better_average():
    assert gate(*cases(("many", 90, 60, 80), ("few", 10, 10, 2)), allowed=0.1) == [
        ("few", 1.0, 0.2)
    ]


def test_a_small_loss_is_allowed_up_to_the_limit():
    data = cases(("a", 10, 10, 7), ("b", 40, 20, 30))
    assert gate(*data, allowed=0.3) == [] and gate(*data, allowed=0.29) == [
        ("a", 1.0, 0.7)
    ]


def test_several_reasons_stand_in_their_order():
    data = cases(("x", 10, 8, 4), ("y", 10, 5, 6), ("z", 10, 9, 0))
    assert [name for name, *_ in gate(*data, allowed=0)] == ["all", "x", "z"]


def test_a_slice_without_rows_is_no_reason():
    rows, truth, old, new, slices = cases(("a", 4, 2, 3))
    assert gate(rows, truth, old, new, {**slices, "nobody": lambda r: False}, 0) == []


def test_a_row_can_be_in_several_slices():
    rows = [{"n": n} for n in range(4)]
    slices = {
        "even": lambda r: r["n"] % 2 == 0,
        "small": lambda r: r["n"] < 2,
        "zero": lambda r: r["n"] == 0,
    }
    # The new model loses row 0 and wins rows 1 and 3.
    got = gate(rows, [7, 7, 7, 7], [7, 0, 7, 0], [0, 7, 7, 7], slices, 0)
    assert got == [("even", 1.0, 0.5), ("zero", 1.0, 0.0)]


def test_the_answers_are_compared_with_the_truth_and_not_with_each_other():
    assert (
        gate(
            [{}, {}],
            ["a", "b"],
            ["x", "b"],
            ["y", "b"],
            {"all rows": lambda r: True},
            0,
        )
        == []
    )
