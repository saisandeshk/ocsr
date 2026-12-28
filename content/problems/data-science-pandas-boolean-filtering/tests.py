import pandas as pd

from _load import load_solution

narrowed = load_solution(__file__).narrowed


def people():
    return pd.DataFrame(
        {"age": [10, 20, 30, None, 50, 60], "job": ["a", "b", None, "a", "c", "b"]},
        index=[5, 6, 7, 8, 9, 10],
    )


def one(step):
    rest, report = narrowed(people(), [step])
    return rest.index.tolist(), report.iloc[0].tolist()


def test_too_small_and_missing_are_counted_apart():
    assert one(("age", ">=", 30)) == ([7, 9, 10], ["age >= 30", 2, 1, 3])


def test_the_borders_belong_to_the_range():
    assert one(("age", "<=", 20)) == ([5, 6], ["age <= 20", 3, 1, 2])


def test_equal_and_not_equal():
    assert one(("job", "==", "b")) == ([6, 10], ["job == b", 3, 1, 2])
    # A row without a job is not kept, although nan != "b" is true.
    assert one(("job", "!=", "b")) == ([5, 8, 9], ["job != b", 2, 1, 3])


def test_one_of_several_values():
    assert one(("job", "in", ["a", "c"])) == ([5, 8, 9], ["job in ['a', 'c']", 2, 1, 3])
    assert one(("job", "not in", ["a", "c"])) == (
        [6, 10],
        ["job not in ['a', 'c']", 3, 1, 2],
    )


def test_each_step_sees_only_what_is_left():
    rest, report = narrowed(
        people(), [("age", ">=", 20), ("job", "!=", "c"), ("age", "<=", 20)]
    )
    assert rest.index.tolist() == [6]
    assert report[["failed", "missing", "left"]].values.tolist() == [
        [1, 1, 4],
        [1, 1, 2],
        [1, 0, 1],
    ]
    assert report.index.tolist() == [0, 1, 2]


def test_the_numbers_of_each_step_add_up():
    steps = [("job", "in", ["a", "b"]), ("age", "<=", 55), ("age", "!=", 10)]
    rest, report = narrowed(people(), steps)
    assert report[["failed", "missing"]].to_numpy().sum() + len(rest) == len(people())


def test_nothing_is_left_and_nothing_breaks():
    rest, report = narrowed(people(), [("age", ">=", 99), ("job", "==", "a")])
    assert (
        len(rest) == 0
        and rest.columns.tolist() == ["age", "job"]
        and report["left"].tolist() == [0, 0]
    )


def test_without_steps_everything_stays():
    rest, report = narrowed(people(), [])
    assert (
        rest.equals(people())
        and report.columns.tolist() == ["step", "failed", "missing", "left"]
        and len(report) == 0
    )


def test_the_table_is_not_changed():
    df = people()
    narrowed(df, [("age", ">=", 30), ("job", "!=", "b")])
    assert df.equals(people())
