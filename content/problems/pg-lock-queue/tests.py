import random

from _load import load_solution

mod = load_solution(__file__)
Lock, CONFLICTS, simulate = mod.Lock, mod.CONFLICTS, mod.simulate


def test_modes_that_get_along_share_the_table():
    lock = Lock()
    assert [
        lock.ask(i, m) for i, m in enumerate(["read", "write", "read", "write"])
    ] == [True] * 4
    assert lock.ask("i", "index") is False
    lock = Lock()
    assert lock.ask(1, "index") and lock.ask(2, "index") and lock.ask(3, "read")


def test_a_reader_waits_behind_a_waiting_change():
    lock = Lock()
    assert lock.ask("report", "read")
    assert not lock.ask("alter", "change")
    assert not lock.ask("customer", "read")
    assert lock.leave("report") == ["alter"]
    assert lock.leave("alter") == ["customer"]
    assert lock.leave("customer") == []


def test_a_waiting_request_only_stops_those_it_is_in_conflict_with():
    lock = Lock()
    lock.ask("w", "write")
    assert not lock.ask("i", "index")
    assert lock.ask("r", "read")
    assert not lock.ask("w2", "write")
    assert lock.leave("r") == []
    assert lock.leave("w") == ["i"]
    assert lock.leave("i") == ["w2"]


def test_who_gives_up_lets_the_others_through():
    lock = Lock()
    lock.ask("report", "read")
    lock.ask("alter", "change")
    lock.ask("a", "read")
    lock.ask("b", "write")
    assert lock.leave("alter") == ["a", "b"]
    assert not lock.ask("index", "index")
    assert lock.leave("b") == ["index"]


def test_several_go_at_once_and_in_order():
    lock = Lock()
    lock.ask("x", "change")
    for who, mode in [
        ("a", "read"),
        ("b", "write"),
        ("c", "index"),
        ("d", "read"),
        ("e", "write"),
    ]:
        assert lock.ask(who, mode) is False
    # c is in conflict with b, who has just got in. e must not pass c.
    assert lock.leave("x") == ["a", "b", "d"]
    assert lock.leave("a") == []
    assert lock.leave("b") == ["c"]
    assert lock.leave("c") == ["e"]


def test_two_changes_take_turns():
    lock = Lock()
    assert (
        lock.ask(1, "change")
        and not lock.ask(2, "change")
        and not lock.ask(3, "change")
    )
    assert lock.leave(2) == []
    assert lock.leave(1) == [3]


def test_the_times_of_a_short_day():
    day = [
        (0, 10, "write", None),
        (1, 5, "index", None),
        (2, 1, "write", None),
        (3, 1, "read", None),
    ]
    assert simulate(day) == [0, 9, 13, 0]
    day[1] = (1, 5, "index", 4)
    assert simulate(day) == [0, None, 3, 0]


def test_random_days_against_a_plain_list():
    """The line as one list of everybody, where one gets in if nobody in front
    is in the way."""
    rng = random.Random(2)
    for _ in range(80):
        lock, people, inside, number = Lock(), [], set(), 0
        for _ in range(80):
            if people and rng.random() < 0.45:
                who = rng.choice(people)
                people.remove(who)
                inside.discard(who)
                result = lock.leave(who)
            else:
                who = (
                    number,
                    rng.choice(["read", "read", "write", "write", "index", "change"]),
                )
                number += 1
                people.append(who)
                result = lock.ask(who, who[1])
            got = []
            for i, (n, mode) in enumerate(people):
                if (n, mode) in inside:
                    continue
                front = {m for _, m in people[:i]}
                later = {m for k, m in people[i + 1 :] if (k, m) in inside}
                if not (front | later) & CONFLICTS[mode]:
                    inside.add((n, mode))
                    got.append((n, mode))
            assert result == (got if isinstance(result, list) else got == [who])
