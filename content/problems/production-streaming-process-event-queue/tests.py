import random

from _load import load_solution

InOrder = load_solution(__file__).InOrder


def test_messages_in_order_go_through():
    line = InOrder(5)
    assert [line.receive(i, c) for i, c in enumerate("abc")] == [
        ["a"],
        ["b"],
        ["c"],
    ] and line.missing() == []


def test_one_message_can_release_many():
    line = InOrder(5)
    assert line.receive(2, "c") == line.receive(1, "b") == line.receive(4, "e") == []
    assert line.missing() == [0, 3] and line.receive(0, "a") == ["a", "b", "c"]
    assert (
        line.missing() == [3]
        and line.receive(3, "d") == ["d", "e"]
        and line.missing() == []
    )


def test_what_was_handled_is_thrown_away():
    line = InOrder(5)
    line.receive(0, "a")
    assert line.receive(0, "again") == [] and line.receive(1, "b") == ["b"]


def test_of_two_that_wait_with_one_number_the_first_stays():
    line = InOrder(5)
    line.receive(1, "first")
    line.receive(1, "second")
    assert line.receive(0, "a") == ["a", "first"]


def test_without_room_a_message_is_forgotten():
    line = InOrder(2)
    for n in (3, 5, 1):
        line.receive(n, n)
    assert line.missing() == [0, 1, 2, 4]
    assert (
        line.receive(0, 0) == [0]
        and line.receive(1, 1) == [1]
        and line.receive(2, 2) == [2, 3]
    )


def test_the_one_that_is_needed_always_gets_in():
    line = InOrder(1)
    line.receive(1, "b")
    assert line.receive(0, "a") == ["a", "b"]
    empty = InOrder(0)
    assert (
        empty.receive(1, "b") == []
        and empty.receive(0, "a") == ["a"]
        and empty.receive(1, "b") == ["b"]
    )


def test_what_was_handled_takes_no_room():
    line = InOrder(1)
    assert line.receive(0, "a") == ["a"] and line.receive(0, "a") == []
    assert line.receive(2, "c") == [] and line.missing() == [1]
    assert line.receive(1, "b") == ["b", "c"]


def test_a_known_message_takes_no_second_place():
    line = InOrder(2)
    line.receive(1, "b")
    line.receive(1, "b")
    line.receive(2, "c")
    assert line.receive(0, "a") == ["a", "b", "c"]


def test_any_disorder_with_repeats_comes_out_in_order():
    rng = random.Random(0)
    for _ in range(100):
        numbers = [n for n in range(30) for _ in range(rng.randint(1, 3))]
        rng.shuffle(numbers)
        line, out = InOrder(100), []
        for n in numbers:
            out += line.receive(n, n)
        assert out == list(range(30)) and line.missing() == []
