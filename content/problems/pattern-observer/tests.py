import pytest

from _load import load_solution

mod = load_solution(__file__)
Publisher = mod.Publisher


def writer(seen, name):
    return lambda event: seen.append(f"{name}{event}")


def test_all_are_called_in_order():
    p, seen = Publisher(), []
    p.publish(0)
    for name in "abc":
        p.subscribe(writer(seen, name))
    assert p.publish(1) is None
    p.publish(2)
    assert seen == ["a1", "b1", "c1", "a2", "b2", "c2"]


def test_a_subscription_can_be_ended_and_ended_again():
    p, seen = Publisher(), []
    p.subscribe(writer(seen, "a"))
    stop = p.subscribe(writer(seen, "b"))
    assert stop() is None
    p.subscribe(writer(seen, "c"))
    stop()
    p.publish(1)
    assert seen == ["a1", "c1"]


def test_the_same_function_twice():
    p, seen = Publisher(), []
    same = writer(seen, "x")
    first = p.subscribe(same)
    p.subscribe(writer(seen, "y"))
    p.subscribe(same)
    p.publish(1)
    first()
    first()
    p.publish(2)
    assert seen == ["x1", "y1", "x1", "y2", "x2"]


def test_nobody_is_skipped_when_somebody_leaves():
    p, seen, stops = Publisher(), [], []

    def leaving(event):
        seen.append(f"b{event}")
        stops[1]()

    stops.append(p.subscribe(writer(seen, "a")))
    stops.append(p.subscribe(leaving))
    stops.append(p.subscribe(writer(seen, "c")))
    p.publish(1)
    p.publish(2)
    assert seen == ["a1", "b1", "c1", "a2", "c2"]


def test_whoever_is_removed_before_their_turn_is_not_called():
    p, seen, stops = Publisher(), [], []
    p.subscribe(lambda event: stops[0]())
    stops.append(p.subscribe(writer(seen, "gone")))
    p.subscribe(writer(seen, "c"))
    p.publish(1)
    assert seen == ["c1"]


def test_whoever_comes_during_an_event_gets_the_next_one():
    p, seen = Publisher(), []

    def inviting(event):
        if event == 1:
            p.subscribe(writer(seen, "new"))
            p.publish(2)

    p.subscribe(inviting)
    p.publish(1)
    assert seen == ["new2"]


def test_all_see_the_events_in_the_same_order():
    p, seen = Publisher(), {"a": [], "b": [], "c": []}

    def chain(event):
        seen["b"].append(event)
        if event < 4:
            p.publish(event + 1)
            p.publish(event + 10)
            # Nothing of it has been distributed yet.
            assert seen["a"][-1] == event

    p.subscribe(seen["a"].append)
    p.subscribe(chain)
    p.subscribe(seen["c"].append)
    p.publish(3)
    assert seen["a"] == seen["b"] == seen["c"] == [3, 4, 13]


def test_an_error_does_not_stop_the_others():
    p, seen = Publisher(), []

    def broken(event):
        if event == 1:
            p.publish(2)
        raise ValueError(event)

    p.subscribe(broken)
    p.subscribe(writer(seen, "b"))
    stop = p.subscribe(lambda event: {}[event])
    p.subscribe(writer(seen, "d"))
    with pytest.raises(ExceptionGroup) as caught:
        p.publish(1)
    errors = caught.value.exceptions
    assert [type(e) for e in errors] == [ValueError, KeyError, ValueError, KeyError]
    assert [e.args for e in errors] == [(1,), (1,), (2,), (2,)]
    assert seen == ["b1", "d1", "b2", "d2"]
    # And it goes on as before.
    stop()
    with pytest.raises(ExceptionGroup) as caught:
        p.publish(5)
    assert len(caught.value.exceptions) == 1 and seen[-2:] == ["b5", "d5"]


def test_a_long_chain_of_events_needs_no_deep_stack():
    p, seen = Publisher(), []

    def onward(event):
        seen.append(event)
        if event < 5000:
            p.publish(event + 1)

    p.subscribe(onward)
    p.publish(0)
    assert seen == list(range(5001))
