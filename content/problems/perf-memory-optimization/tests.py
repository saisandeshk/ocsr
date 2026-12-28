import random

from _load import load_solution

mod = load_solution(__file__)
plan, most_alive = mod.plan, mod.most_alive


def collide(tensors, places):
    """Two that are there at the same time and lie over each other."""
    for i, (a, size, first, last) in enumerate(tensors):
        for b, other, begins, ends in tensors[:i]:
            meet = first <= ends and begins <= last
            if meet and places[a] < places[b] + other and places[b] < places[a] + size:
                return a, b


def some(rng, n):
    out = []
    for i in range(n):
        first = rng.randint(0, 12)
        out.append((f"t{i:02}", rng.randint(1, 9), first, first + rng.randint(0, 5)))
    return out


def test_two_that_never_meet_have_one_place():
    assert plan([("a", 8, 0, 1), ("b", 8, 2, 3)]) == ({"a": 0, "b": 0}, 8)


def test_a_shared_line_means_that_they_meet():
    assert plan([("a", 8, 0, 2), ("b", 8, 2, 3)]) == ({"a": 0, "b": 8}, 16)


def test_the_largest_one_is_placed_first():
    assert plan([("small", 1, 0, 5), ("large", 9, 0, 5)]) == (
        {"large": 0, "small": 9},
        10,
    )
    # Equal sizes: the earlier first line, then the name.
    assert plan([("c", 2, 1, 9), ("b", 2, 0, 9), ("a", 2, 1, 9)])[0] == {
        "b": 0,
        "a": 2,
        "c": 4,
    }


def test_a_gap_is_used_if_the_tensor_fits():
    # b is gone when d begins, so there are 5 bytes free between a and c.
    tensors = [("a", 9, 0, 9), ("b", 5, 0, 2), ("c", 4, 0, 9), ("d", 3, 5, 9)]
    assert plan(tensors) == ({"a": 0, "b": 9, "c": 14, "d": 9}, 18)
    assert plan([*tensors[:3], ("d", 6, 5, 9)])[0]["d"] == 9


def test_those_in_the_way_may_lie_over_each_other():
    # x is long and y is short, both begin at byte 0, and z meets both.
    tensors = [("x", 10, 0, 1), ("y", 4, 2, 3), ("z", 3, 1, 2)]
    assert plan(tensors) == ({"x": 0, "y": 0, "z": 10}, 13)


def test_no_tensors_need_no_memory():
    assert plan([]) == ({}, 0) and most_alive([]) == 0


def test_the_most_that_is_there_at_one_time():
    assert (
        most_alive([("a", 4, 0, 2), ("b", 5, 2, 4), ("c", 6, 3, 3), ("d", 1, 0, 9)])
        == 12
    )


def test_random_plans_never_let_two_collide():
    rng = random.Random(0)
    for _ in range(200):
        tensors = some(rng, rng.randint(1, 14))
        places, size = plan(tensors)
        assert collide(tensors, places) is None and min(places.values()) == 0
        assert size == max(places[name] + s for name, s, _, _ in tensors)
        assert most_alive(tensors) <= size <= sum(t[1] for t in tensors)


def test_each_tensor_stands_as_low_as_it_can():
    rng = random.Random(1)
    for _ in range(100):
        tensors = sorted(some(rng, 9), key=lambda t: (-t[1], t[2], t[0]))
        places, _ = plan(tensors)
        for i, (name, *_) in enumerate(tensors):
            for lower in range(places[name]):
                assert collide(tensors[: i + 1], {**places, name: lower}) is not None
