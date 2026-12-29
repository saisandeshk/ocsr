import pytest

from _load import load_solution

Process = load_solution(__file__).Process


def recorder(process, signals):
    """Installs handlers that write down the number of their signal."""
    seen = []
    for signal in signals:
        process.handle(signal, lambda p, signal=signal: seen.append(signal))
    return seen


def test_a_signal_runs_its_handler_at_once():
    process = Process()
    seen = recorder(process, [2, 10])
    for signal in (2, 10, 2):
        process.send(signal)
    assert seen == [2, 10, 2]
    assert process.pending == set() and process.ended is None


def test_without_a_handler_most_signals_end_the_process():
    process = Process()
    for quiet in (17, 18, 23, 28):
        process.send(quiet)
    process.handle(2, "ignore")
    process.send(2)
    assert process.ended is None
    process.handle(2, "default")
    process.send(2)
    process.send(15)
    assert process.ended == 2


def test_a_blocked_signal_waits_and_is_not_counted():
    process = Process()
    seen = recorder(process, [10, 12])
    process.mask({10, 12})
    for signal in (12, 10, 12, 12, 10):
        process.send(signal)
    assert seen == [] and process.pending == {10, 12}
    process.mask({12})
    assert seen == [10] and process.pending == {12}
    process.mask(set())
    assert seen == [10, 12] and process.pending == set()


def test_mask_returns_the_old_set_and_keeps_the_new_one():
    process = Process()
    mine = {10}
    assert process.mask(mine) == set()
    mine.add(12)
    old = process.mask({14})
    assert old == {10}
    process.send(12)
    assert process.ended == 12
    assert mine == {10, 12}


def test_a_signal_during_its_own_handler_comes_once_afterwards():
    process, log = Process(), []

    def handler(p):
        log.append("in")
        if len(log) == 1:
            for _ in range(3):
                p.send(10)
            log.append(sorted(p.pending))
        log.append("out")

    process.handle(10, handler)
    process.send(10)
    assert log == ["in", [10], "out", "in", "out"]


def test_another_signal_interrupts_a_handler():
    process, log = Process(), []

    def outer(p):
        log.append("outer in")
        p.send(12)
        log.append("outer out")

    process.handle(10, outer)
    process.handle(12, lambda p: log.append("inner"))
    process.send(10)
    assert log == ["outer in", "inner", "outer out"]


def test_the_mask_from_before_comes_back_after_a_handler():
    process, seen = Process(), []

    def handler(p):
        assert p.mask({12, 14}) == {10, 15}
        p.send(12)
        p.send(14)
        seen.append(10)

    process.handle(10, handler)
    process.handle(12, lambda p: seen.append(12))
    process.handle(14, lambda p: seen.append(14))
    process.mask({15})
    process.send(10)
    assert seen == [10, 12, 14]
    assert process.mask(set()) == {15}


def test_the_action_is_looked_up_at_the_delivery():
    process = Process()
    process.handle(10, "ignore")
    process.mask({10, 12})
    process.send(10)
    process.send(12)
    assert process.pending == {10, 12}
    seen = recorder(process, [10])
    process.handle(12, "ignore")
    process.mask(set())
    assert seen == [10] and process.ended is None


def test_nine_cannot_be_stopped_by_anything():
    process = Process()
    seen = recorder(process, [10, 12])
    for signal in (9, 19):
        for action in ("ignore", "default", print):
            with pytest.raises(ValueError):
                process.handle(signal, action)
    process.mask({9, 10, 12, 19})
    process.send(12)
    process.send(9)
    assert process.ended == 9
    assert process.mask(set()) == {10, 12}
    process.send(10)
    assert seen == [] and process.ended == 9


def test_what_is_ready_is_decided_anew_after_each_action():
    process, seen = Process(), []

    def twelve(p):
        seen.append(12)
        p.mask({3, 5, 12, 14})
        p.send(5)
        p.send(3)

    process.handle(12, twelve)
    for signal in (3, 5, 14):
        process.handle(signal, lambda p, signal=signal: seen.append(signal))
    process.mask({12, 14})
    process.send(14)
    process.send(12)
    process.mask(set())
    assert seen == [12, 3, 5, 14]
