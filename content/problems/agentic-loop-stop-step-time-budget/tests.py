from _load import load_solution

_module = load_solution(__file__)
find_loop_stop, tokens_read, calls_within = (
    _module.find_loop_stop,
    _module.tokens_read,
    _module.calls_within,
)


def test_a_run_that_finishes():
    assert find_loop_stop([(1, "search"), (2, "finish"), (3, "search")], 10, 100) == (
        2,
        "FINISHED",
    )
    assert find_loop_stop([(1, "finish")], 10, 100) == (1, "FINISHED")


def test_a_run_that_uses_up_its_steps():
    assert find_loop_stop([(i, "search") for i in range(9)], 4, 100) == (
        4,
        "STEP_BUDGET",
    )


def test_a_run_that_uses_up_its_time():
    # The times count from the start: they are not added up.
    assert find_loop_stop([(20, "a"), (30, "a"), (45, "a"), (60, "a")], 10, 40) == (
        3,
        "TIME_BUDGET",
    )


def test_reaching_the_time_exactly_is_enough():
    assert find_loop_stop([(9.9, "a"), (10.0, "a"), (11, "a")], 10, 10.0) == (
        2,
        "TIME_BUDGET",
    )


def test_finishing_beats_both_budgets():
    assert find_loop_stop([(1, "a"), (99, "finish")], 2, 50) == (2, "FINISHED")


def test_steps_come_before_time():
    assert find_loop_stop([(1, "a"), (99, "a")], 2, 50) == (2, "STEP_BUDGET")


def test_a_run_that_goes_on():
    assert find_loop_stop([(1, "a"), (2, "a")], 10, 100) == (2, "RUNNING")
    assert find_loop_stop([], 10, 100) == (0, "RUNNING")


def test_each_call_reads_all_turns_before_it():
    # 100, then 100 + 10, then 100 + 10 + 20.
    # The 40 of the last turn are read by nobody.
    assert tokens_read(100, [10, 20, 40]) == [100, 110, 130]
    assert tokens_read(100, [7]) == [100]
    assert tokens_read(100, []) == []


def test_the_formula_for_even_turns():
    n, p, t = 37, 1200, 350
    assert sum(tokens_read(p, [t] * n)) == n * p + n * (n - 1) // 2 * t


def test_calls_within_a_budget():
    # The totals are 100, 210 and 340.
    turns = [10, 20, 40]
    assert [
        calls_within(100, turns, budget)
        for budget in (99, 100, 209, 210, 339, 340, 9999)
    ] == [0, 1, 1, 2, 2, 3, 3]


def test_no_turns_mean_no_calls():
    assert calls_within(100, [], 1000) == 0


def test_a_long_run_is_added_up_only_once():
    n = 100_000
    turns = [3] * n
    assert tokens_read(50, turns)[-1] == 50 + 3 * (n - 1)
    assert calls_within(50, turns, 10**12) == n
    assert turns == [3] * n
