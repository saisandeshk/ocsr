import random
import time

from _load import load_solution

mod = load_solution(__file__)
producers, limit, simulate = mod.producers, mod.limit, mod.simulate

LATENCY = {"add": 1, "multiply": 3, "load": 10}


def random_program(rng, n):
    names = "abcdef"
    return [
        (
            rng.choice(list(LATENCY)),
            rng.choice(names),
            tuple(rng.choices(names, k=rng.randrange(3))),
        )
        for _ in range(n)
    ]


def check(program, times, latency, window, width):
    """The rules of the page, one after the other, for a finished table."""
    needs = producers(program)
    assert len(times) == len(program)
    enter, start, done, leave = zip(*times)
    n, last = len(program), max(leave)
    entered_before = [sum(e < c for e in enter) for c in range(last + 2)]
    for i, (kind, *_) in enumerate(program):
        assert done[i] == start[i] + latency[kind] - 1
        assert enter[i] < start[i] and done[i] < leave[i]
        assert all(p is None or done[p] < start[i] for p in needs[i])
    for c in range(1, last + 1):
        leaving = [i for i in range(n) if leave[i] == c]
        starting = [i for i in range(n) if start[i] == c]
        entering = [i for i in range(n) if enter[i] == c]
        assert max(len(leaving), len(starting), len(entering)) <= width
        gone = sum(t <= c for t in leave)
        assert all(t <= c for t in leave[:gone])
        if gone < n and gone < entered_before[c] and done[gone] < c:
            assert len(leaving) == width
        could = [
            i
            for i in range(n)
            if enter[i] < c <= start[i]
            and all(p is None or done[p] < c for p in needs[i])
        ]
        assert starting == could[:width]
        inside = entered_before[c] - gone
        assert len(entering) == min(width, window - inside, n - entered_before[c])


def test_producers_are_the_last_writers():
    program = [
        ("load", "a", ()),
        ("add", "b", ("a", "z")),
        ("add", "a", ("a", "a")),
        ("add", "c", ("b", "a")),
        ("load", "b", ()),
        ("add", "b", ("b", "c")),
    ]
    assert producers(program) == [(), (0, None), (0, 0), (1, 2), (), (4, 3)]
    assert producers([]) == []


def test_the_limit_is_the_longest_chain():
    program = [
        ("load", "a", ()),
        ("multiply", "b", ("a",)),
        ("multiply", "c", ("z",)),
        ("add", "d", ("c", "b")),
        ("load", "a", ()),
        ("add", "a", ("a",)),
    ]
    assert limit(program, LATENCY) == 14
    assert limit(program[2:], LATENCY) == 11
    assert limit([], LATENCY) == 0


def test_a_single_instruction_goes_through_all_stations():
    assert simulate([("load", "a", ())], LATENCY, 4, 1) == [(1, 2, 11, 12)]
    assert simulate([], LATENCY, 4, 1) == []


def test_a_short_program_by_hand():
    program = [
        ("multiply", "a", ()),
        ("add", "b", ("a",)),
        ("add", "a", ()),
        ("add", "c", ("a",)),
    ]
    assert simulate(program, LATENCY, window=8, width=2) == [
        (1, 2, 4, 5), (1, 5, 5, 6), (2, 3, 3, 6), (2, 4, 4, 7)
    ]  # fmt: skip
    assert simulate(program, LATENCY, window=2, width=1) == [
        (1, 2, 4, 5), (2, 5, 5, 6), (5, 6, 6, 7), (6, 7, 7, 8)
    ]  # fmt: skip


def test_a_window_of_one_does_one_thing_at_a_time():
    program = random_program(random.Random(1), 20)
    times = simulate(program, LATENCY, window=1, width=4)
    for (kind, *_), (enter, _, _, leave) in zip(program, times):
        assert leave - enter == LATENCY[kind] + 1
    assert all(a[3] == b[0] for a, b in zip(times, times[1:]))


def test_without_limits_only_the_chains_count():
    rng = random.Random(2)
    for _ in range(10):
        program = random_program(rng, 30)
        times = simulate(program, LATENCY, window=100, width=100)
        assert max(done for _, _, done, _ in times) == limit(program, LATENCY) + 1
        assert all(enter == 1 for enter, *_ in times)
        assert [t[3] for t in times] == [
            max(d for _, _, d, _ in times[: i + 1]) + 1 for i in range(30)
        ]


def test_random_programs_follow_every_rule():
    rng = random.Random(3)
    for _ in range(40):
        program = random_program(rng, rng.randint(1, 30))
        window, width = rng.randint(1, 12), rng.randint(1, 4)
        check(
            program, simulate(program, LATENCY, window, width), LATENCY, window, width
        )


def test_misses_overlap_if_the_window_is_large_enough():
    program = [
        ("load", f"x{i}", ()) if i % 8 == 0 else ("add", "y", ()) for i in range(80)
    ]
    latency = {"load": 500, "add": 1}
    end = {w: simulate(program, latency, w, 4)[-1][3] for w in (8, 9, 16, 17, 80)}
    assert end[8] > 10 * 500 > 5 * 500 + 200 > end[16] >= end[17] > end[80]
    assert end[80] < 550


def test_long_waits_do_not_take_long():
    program = random_program(random.Random(4), 2000)
    begin = time.thread_time()
    times = simulate(program, {"add": 1, "multiply": 50, "load": 300}, 200, 4)
    assert time.thread_time() - begin < 5
    assert times[-1][3] > 10_000
