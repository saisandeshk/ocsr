import random

from _load import load_solution

mod = load_solution(__file__)
Task, simulate = mod.Task, mod.simulate


def both(*tasks):
    """The line without inheritance, and the one with it."""
    return tuple(simulate(list(tasks), inherit)[0] for inherit in (False, True))


def test_the_more_important_task_comes_first():
    line, finished = simulate([Task(0, 1, ".."), Task(0, 5, "...")], False)
    assert line == "11100" and finished == [5, 3]


def test_a_task_that_comes_later_interrupts():
    line, finished = simulate([Task(0, 1, "...."), Task(2, 5, "..")], False)
    assert line == "001100" and finished == [6, 4]


def test_nobody_runs_before_anybody_has_come():
    assert simulate([Task(2, 1, "."), Task(5, 1, ".")], True) == ("--0--1", [3, 6])


def test_of_equal_ones_the_first_in_the_list_runs():
    assert both(Task(1, 3, "..."), Task(0, 3, "..")) == ("10001",) * 2


def test_a_lock_makes_even_the_most_important_task_wait():
    line, finished = simulate([Task(0, 1, "A...a."), Task(1, 5, ".A.a")], False)
    assert line == "0100" + "1" + "0" and finished == [6, 5]


def test_a_task_in_the_middle_delays_the_most_important_one():
    tasks = Task(0, 1, "A...a"), Task(2, 9, "A.a"), Task(2, 5, "....")
    assert both(*tasks) == ("00222201", "00012222")
    assert simulate(list(tasks), False)[1] == [7, 8, 6]
    assert simulate(list(tasks), True)[1] == [3, 4, 8]


def test_a_priority_is_handed_on_over_several_locks():
    # 2 waits for B, its owner 1 waits for A, and 0 has A.
    tasks = (
        Task(0, 1, "A....a"),
        Task(1, 2, "B.A.ab"),
        Task(3, 9, "B.b"),
        Task(3, 5, "..."),
    )
    without, with_it = both(*tasks)
    assert without == "010" + "333" + "00" + "12"
    assert with_it == "010" + "00" + "12" + "333"


def test_the_borrowed_priority_ends_with_the_lock():
    tasks = Task(0, 1, "A..a..."), Task(1, 9, "A.a"), Task(1, 5, "..")
    assert both(*tasks)[1] == "00" + "1" + "22" + "000"


def test_a_lock_that_nobody_wants_raises_nobody():
    tasks = Task(0, 1, "A...a"), Task(1, 5, ".."), Task(1, 9, "B.b")
    assert both(*tasks) == ("021100", "021100")


def test_without_locks_both_ways_are_the_same():
    rng = random.Random(0)
    for _ in range(50):
        tasks = [
            Task(rng.randint(0, 9), rng.randint(1, 5), "." * rng.randint(1, 5))
            for _ in range(5)
        ]
        without, with_it = both(*tasks)
        assert without == with_it
        assert sum(c != "-" for c in without) == sum(len(t.steps) for t in tasks)


def test_the_wait_is_bounded_by_the_time_with_the_lock():
    # However long the middle takes, the important task waits for "A.....a" at most.
    for middle in (1, 10, 200):
        tasks = [Task(0, 1, "..A.....a."), Task(3, 9, ".A.a"), Task(3, 5, "." * middle)]
        assert simulate(tasks, True)[1][1] == 9
        assert simulate(tasks, False)[1][1] == 9 + middle


def test_giving_back_one_of_two_locks_keeps_what_the_other_one_demands():
    tasks = [
        Task(0, 1, "AB..b..a."),
        Task(1, 9, "B.b"),
        Task(1, 8, "A.a"),
        Task(1, 5, "..."),
    ]
    line, finished = simulate(tasks, True)
    assert line == "00" + "1" + "00" + "2" + "333" + "0"
    assert finished == [10, 3, 6, 9]


def test_two_locks_are_held_at_once_and_given_back_together():
    tasks = Task(0, 1, "AB...ab"), Task(1, 9, "B.b"), Task(1, 8, "A.a")
    line, finished = simulate(list(tasks), True)
    assert line == "00012" and finished == [3, 4, 5]
