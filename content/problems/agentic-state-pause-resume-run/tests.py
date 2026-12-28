import pytest

from _load import load_solution

Journal = load_solution(__file__).Journal


def test_the_first_start_does_everything_and_writes_it_down():
    entries = []
    j = Journal(entries)
    assert j.step("a", lambda: 1) == 1 and j.step("b", lambda: "two") == "two"
    assert entries == [("a", 1), ("b", "two")]


def test_the_second_start_only_looks_up():
    j = Journal([("a", 1), ("b", 2)])
    assert j.step("a", lambda: 1 / 0) == 1 and j.step("b", lambda: 1 / 0) == 2


def test_after_the_last_entry_it_goes_on_for_real():
    entries = [("a", 1)]
    j = Journal(entries)
    assert [
        j.step("a", lambda: 99),
        j.step("b", lambda: 2),
        j.step("c", lambda: 3),
    ] == [1, 2, 3]
    assert entries == [("a", 1), ("b", 2), ("c", 3)]


def test_a_step_that_fails_is_not_written_down_and_can_be_tried_again():
    entries = []
    j = Journal(entries)
    with pytest.raises(ZeroDivisionError):
        j.step("a", lambda: 1 / 0)
    assert entries == [] and j.step("a", lambda: 5) == 5 and entries == [("a", 5)]


def test_nothing_is_a_result_too():
    calls = []
    entries = []
    Journal(entries).step("log", lambda: calls.append("x"))
    Journal(entries).step("log", lambda: calls.append("x"))
    assert calls == ["x"] and entries == [("log", None)]


def test_steps_of_the_same_name_are_told_apart_by_their_place():
    entries = []
    first = Journal(entries)
    numbers = iter([4, 7])
    assert [first.step("dice", lambda: next(numbers)) for _ in range(2)] == [4, 7]
    again = Journal(entries)
    assert [again.step("dice", lambda: next(numbers)) for _ in range(2)] == [4, 7]


def test_a_changed_program_is_noticed():
    entries, calls = [("a", 1), ("b", 2)], []
    j = Journal(entries)
    j.step("a", lambda: 1)
    with pytest.raises(ValueError):
        j.step("new", lambda: calls.append(1))
    assert not calls and entries == [("a", 1), ("b", 2)]


def test_a_long_run_is_crashed_at_every_step():
    def agent(j, log, crash_at):
        total = 0
        for i in range(10):

            def do(i=i):
                if i == crash_at:
                    raise RuntimeError
                log.append(i)
                return i * i

            total += j.step(f"part {i}", do)
        return total

    entries, log = [], []
    for crash_at in range(10):
        with pytest.raises(RuntimeError):
            agent(Journal(entries), log, crash_at)
    assert agent(Journal(entries), log, None) == 285 and log == list(range(10))
