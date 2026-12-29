import pytest

from _load import load_solution

mod = load_solution(__file__)
Loop = mod.Loop


def test_two_that_wait_do_not_add_up():
    loop, log = Loop(), []

    def sleeper(name, *times):
        for t in times:
            yield t
            log.append((loop.now, name))

    loop.start(sleeper("a", 3, 1))
    loop.start(sleeper("b", 1, 1, 1.5))
    assert log == [] and loop.now == 0
    loop.run()
    assert log == [(1, "b"), (2, "b"), (3, "a"), (3.5, "b"), (4, "a")] and loop.now == 4


def test_everybody_gets_a_turn_in_order():
    loop, log = Loop(), []

    def talker(name):
        for i in range(3):
            log.append(name + str(i))
            yield 0

    for name in "abc":
        loop.start(talker(name))
    loop.run()
    assert (
        log == ["a0", "b0", "c0", "a1", "b1", "c1", "a2", "b2", "c2"] and loop.now == 0
    )


def test_a_result_reaches_everybody_who_waits():
    loop, got = Loop(), []

    def work():
        yield 5
        return "done"

    def wait(name, before):
        yield before
        value = yield task
        got.append((loop.now, name, value))

    task = loop.start(work())
    for name, before in (("late", 9), ("second", 2), ("first", 1)):
        loop.start(wait(name, before))
    loop.run()
    assert got == [(5, "first", "done"), (5, "second", "done"), (9, "late", "done")]
    assert task.done and task.result == "done" and task.error is None


def test_a_task_without_any_waiting():
    loop = Loop()

    def at_once():
        return 7
        yield

    def outer():
        return (yield loop.start(at_once())) + (yield loop.start(at_once()))

    task = loop.start(outer())
    assert not task.done
    loop.run()
    assert task.result == 14


def test_an_error_comes_out_where_somebody_waits():
    loop, log = Loop(), []

    def broken():
        yield 1
        raise ValueError("no")

    def careful():
        try:
            yield bad
        except ValueError as error:
            log.append(str(error))
        yield 2
        return "fine"

    def careless():
        yield bad
        log.append("never")

    bad = loop.start(broken())
    a, b = loop.start(careful()), loop.start(careless())
    loop.run()
    assert log == ["no"] and a.result == "fine" and a.error is None
    assert b.done and b.error is bad.error and isinstance(b.error, ValueError)
    assert loop.now == 3


def test_an_error_of_a_task_that_ended_before():
    loop = Loop()

    def broken():
        raise KeyError("x")
        yield

    def late():
        yield 4
        try:
            yield bad
        except KeyError:
            return loop.now

    bad, task = loop.start(broken()), loop.start(late())
    loop.run()
    assert task.result == 4


def test_work_in_one_piece_stops_all_others():
    loop, log = Loop(), []

    def sleeper(name, t):
        yield t
        log.append((loop.now, name))

    def hard():
        yield 1
        loop.now += 10

    for name, t in (("c", 4), ("a", 2), ("b", 2), ("d", 12)):
        loop.start(sleeper(name, t))
    loop.start(hard())
    loop.run()
    assert log == [(11, "a"), (11, "b"), (11, "c"), (12, "d")]


def test_sleepers_come_only_after_the_queue():
    loop, log = Loop(), []

    def nap():
        yield 0
        log.append("nap")

    def chain(n):
        log.append(n)
        if n:
            yield loop.start(chain(n - 1))

    loop.start(nap())
    loop.start(chain(3))
    loop.run()
    assert log == [3, 2, 1, 0, "nap"]


def test_the_loop_can_be_used_again():
    loop = Loop()

    def nap():
        yield 1
        return loop.now

    loop.run()
    first = loop.start(nap())
    loop.run()
    second = loop.start(nap())
    loop.run()
    assert (first.result, second.result) == (1, 2)


def test_ten_thousand_tasks_in_one_thread():
    loop = Loop()

    def one(i):
        yield i % 7
        return i

    def all_():
        tasks = [loop.start(one(i)) for i in range(10_000)]
        total = 0
        for task in tasks:
            total += yield task
        return total

    task = loop.start(all_())
    loop.run()
    assert task.result == sum(range(10_000)) and loop.now == 6


def test_a_mistake_of_the_loop_is_not_hidden():
    loop = Loop()

    def leaves():
        yield 1
        raise KeyboardInterrupt

    loop.start(leaves())
    with pytest.raises(KeyboardInterrupt):
        loop.run()
