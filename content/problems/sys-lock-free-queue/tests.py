import time

import pytest

from _load import load_solution

mod = load_solution(__file__)
explore, enqueue, dequeue = mod.explore, mod.enqueue, mod.dequeue
empty_queue, perform = mod.empty_queue, mod.perform


def adds_one():
    n = yield "read", "n"
    yield "write", "n", n + 1
    return n + 1


def adds_one_safely():
    while True:
        n = yield "read", "n"
        if (yield "cas", "n", n, n + 1):
            return n + 1


def thread(*operations):
    """A program that does these operations and returns all it has taken out."""

    def program():
        taken = []
        for what in operations:
            if what == "get":
                taken.append((yield from dequeue()))
            else:
                yield from enqueue(f"node {what}", what)
        return tuple(taken)

    return program


def outcomes_of_a_queue(*threads):
    """All outcomes if no operation can be interrupted."""
    found = set()

    def go(places, queue, taken):
        if all(p == len(t) for p, t in zip(places, threads)):
            found.add(taken)
        for i, (p, t) in enumerate(zip(places, threads)):
            if p == len(t):
                continue
            after, got = queue, taken
            if t[p] == "get":
                value = queue[0] if queue else None
                got = (*taken[:i], (*taken[i], value), *taken[i + 1 :])
                after = queue[1:]
            else:
                after = (*queue, t[p])
            go((*places[:i], p + 1, *places[i + 1 :]), after, got)

    go((0,) * len(threads), (), ((),) * len(threads))
    return found


def alone(memory, program, most=1000):
    """Runs a thread without interruption. Returns its result and how much it asked."""
    steps, answer = program(), None
    for count in range(most):
        try:
            answer = perform(memory, steps.send(answer))
        except StopIteration as stop:
            return stop.value, count
    raise AssertionError("the thread does not come to an end")


def test_explore_finds_the_lost_update():
    memory = {"n": 0}
    assert explore(memory, [adds_one]) == {(1,)}
    assert explore(memory, [adds_one, adds_one]) == {(1, 2), (2, 1), (1, 1)}
    assert memory == {"n": 0}


def test_explore_with_compare_and_swap():
    assert explore({"n": 5}, [adds_one_safely] * 2) == {(6, 7), (7, 6)}
    assert len(explore({"n": 0}, [adds_one_safely] * 3)) == 6


def test_explore_joins_orders_that_lead_to_the_same_situation():
    def reads():
        for _ in range(12):
            yield "read", "n"
        return "ready"

    begin = time.thread_time()
    assert explore({"n": 0}, [reads, reads]) == {("ready", "ready")}
    assert time.thread_time() - begin < 1


def test_explore_finds_a_thread_that_waits_forever():
    def waits():
        while (yield "read", "flag") == 0:
            pass

    def opens():
        yield "write", "flag", 1

    with pytest.raises(RuntimeError):
        explore({"flag": 0}, [waits, opens])
    assert explore({"flag": 1}, [waits], limit=1) == {(None,)}


def test_as_many_requests_as_the_limit_are_allowed():
    assert explore({"n": 0}, [adds_one], limit=2) == {(1,)}
    with pytest.raises(RuntimeError):
        explore({"n": 0}, [adds_one], limit=1)


def test_a_node_and_a_value_can_be_zero():
    memory = empty_queue()
    steps, answer = enqueue(0, 0), None
    while memory["start", "next"] is None:
        answer = perform(memory, steps.send(answer))
    # The tail lags behind, and the next one is the node 0.
    alone(memory, lambda: enqueue("node 1", 1))
    assert [alone(memory, dequeue)[0] for _ in range(3)] == [0, 1, None]


def test_one_thread_gets_its_values_in_order():
    memory = empty_queue()
    result, _ = alone(
        memory, thread("get", 1, 2, "get", 3, "get", "get", "get", 4, "get")
    )
    assert result == (None, 1, 2, 3, None, 4)
    assert memory["head"] == memory["tail"] == "node 4"


@pytest.mark.parametrize(
    "threads",
    [
        ((1, 2), ("get", "get")),
        ((1, "get"), (2, "get")),
        ((1, "get", "get"), (2,)),
        ((1,), (2,), ("get",)),
        ((1, "get"), ("get",), ("get",)),
    ],
)
def test_the_queue_behaves_as_if_nothing_were_interrupted(threads):
    outcomes = explore(empty_queue(), [thread(*t) for t in threads])
    assert outcomes == outcomes_of_a_queue(*threads)


@pytest.mark.parametrize("stopped", [(1,), ("get",), (1, "get")])
def test_a_thread_that_stops_does_not_stop_the_others(stopped):
    for before in range(30):
        memory = empty_queue()
        alone(memory, thread(8, 9))
        steps, answer = thread(*stopped)(), None
        try:
            for _ in range(before):
                answer = perform(memory, steps.send(answer))
        except StopIteration:
            return
        for operation in (2, "get", "get", "get", "get", 3, "get"):
            result, count = alone(memory, thread(operation), most=41)
            assert count <= 40
        assert result == (3,) and memory["tail"] == "node 3"
    raise AssertionError("the operations take more than 30 requests without a rival")


def test_a_late_thread_finds_a_tail_that_lags_behind():
    memory = empty_queue()
    steps, answer = enqueue("node 1", 1), None
    while memory["start", "next"] is None:
        answer = perform(memory, steps.send(answer))
    assert memory["tail"] == "start"
    assert alone(memory, thread("get", "get", 2, "get"))[0] == (1, None, 2)
