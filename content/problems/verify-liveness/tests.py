import random
from itertools import combinations

import pytest

from _load import load_solution

mod = load_solution(__file__)
graph, trap, starves, lock = mod.graph, mod.trap, mod.starves, mod.lock

KINDS = ("none", "weak", "strong")
OUT = ("out", "out", 0)


def waits(state):
    return state[0] == "waits"


def able(steps, state):
    return {t for t, _ in steps[state]}


def is_trap(steps, states, fairness):
    """The definition: can a fair run visit exactly these states again and again?"""
    if not any(steps[s] for s in states):
        return len(states) == 1
    inner = {s: [(t, a) for t, a in steps[s] if a in states] for s in states}
    if not all(inner.values()):
        return False
    for begin in states:
        seen, work = {begin}, [begin]
        while work:
            for _, after in inner[work.pop()]:
                if after not in seen:
                    seen.add(after)
                    work.append(after)
        if seen != set(states):
            return False
    active = {t for s in states for t, _ in inner[s]}
    can = [able(steps, s) for s in states]
    if fairness == "weak":
        return set.intersection(*can) <= active
    return fairness == "none" or set.union(*can) <= active


def is_right(steps, start, found, bad, fairness):
    """Whether a way and a loop are a fair run that ends in bad states forever."""
    way, loop = found
    here = start
    for thread, after in way:
        assert (thread, after) in steps[here], "nobody can do this step"
        here = after
    home, visited = here, [here]
    for thread, after in loop:
        assert (thread, after) in steps[here], "nobody can do this step"
        here = after
        visited.append(here)
    assert here == home, "the loop does not come back"
    assert all(s in bad for s in visited)
    if not loop:
        assert not steps[home], "the run could go on"
        return
    active, can = {t for t, _ in loop}, [able(steps, s) for s in visited]
    if fairness == "weak":
        assert set.intersection(*can) <= active, "a thread is passed over"
    if fairness == "strong":
        assert set.union(*can) <= active, "a thread is passed over"


def random_system(rng, n, threads):
    return {
        s: list(
            {
                (rng.randrange(threads), rng.randrange(n))
                for _ in range(rng.randrange(4))
            }
        )
        for s in range(n)
    }


def test_the_graph_has_every_state_that_can_be_reached():
    steps = graph(0, lambda n: ((t, (n + t) % 6) for t in (2, 4)))
    assert set(steps) == {0, 2, 4}
    assert sorted(steps[4]) == [(2, 0), (4, 2)]
    assert graph("end", lambda state: []) == {"end": []}
    assert len(graph(0, lambda n: [(0, n + 1)] if n < 5000 else [])) == 5001


def test_a_trap_is_a_loop_or_an_end():
    steps = {0: [(0, 1)], 1: [(0, 2), (1, 3)], 2: [(0, 1)], 3: []}
    assert trap(steps, {0, 1, 2}, "none") == {1, 2}
    assert trap(steps, {0, 1}, "none") is None, "a run goes on if it can"
    assert trap(steps, {0, 3}, "none") == {3}
    assert trap(steps, set(), "none") is None
    assert trap({0: [(0, 0)]}, {0}, "strong") == {0}, "a step may change nothing"


def test_weak_and_strong_fairness_on_the_smallest_graphs():
    always = {0: [(0, 1), (1, 9)], 1: [(0, 0), (1, 9)], 9: []}
    now_and_then = {0: [(0, 1), (1, 9)], 1: [(0, 0)], 9: []}
    for steps, right in (
        (always, (True, False, False)),
        (now_and_then, (True, True, False)),
    ):
        for fairness, found in zip(KINDS, right):
            assert trap(steps, {0, 1}, fairness) == ({0, 1} if found else None)


def test_a_strong_trap_can_hide_in_a_larger_part():
    steps = {
        0: [(0, 1), (0, 2)],
        1: [(0, 0)],
        2: [(0, 3), (1, 9)],
        3: [(0, 0)],
        9: [],
    }
    before = {s: list(found) for s, found in steps.items()}
    assert trap(steps, {0, 1, 2, 3}, "strong") == {0, 1}
    assert trap(steps, {0, 1, 2, 3}, "weak") is not None
    assert steps == before


@pytest.mark.parametrize("fairness", KINDS)
def test_random_graphs_agree_with_the_definition(fairness):
    rng = random.Random(7)
    found_some = 0
    for _ in range(150):
        n = rng.randrange(1, 7)
        steps = random_system(rng, n, 3)
        states = {s for s in range(n) if rng.random() < 0.8}
        found = trap(steps, set(states), fairness)
        exists = any(
            is_trap(steps, set(part), fairness)
            for size in range(1, len(states) + 1)
            for part in combinations(sorted(states), size)
        )
        assert (found is not None) == exists
        if found is not None:
            found_some += 1
            assert set(found) <= states and is_trap(steps, set(found), fairness)
    assert 10 < found_some < 145


def test_three_locks_need_three_kinds_of_scheduler():
    def simple(other, mine):
        return other != "in"

    def polite(other, mine):
        return other == "out" or mine

    right = {
        (simple, True): (False, False, False),
        (simple, False): (False, False, True),
        (polite, True): (False, True, True),
        (polite, False): (True, True, True),
    }
    for (may_enter, spins), holds in right.items():
        moves = lock(may_enter, spins)
        steps = graph(OUT, moves)
        bad = {s for s in steps if waits(s)}
        for fairness, good in zip(KINDS, holds):
            found = starves(OUT, moves, waits, fairness)
            assert (found is None) == good, (may_enter.__name__, spins, fairness)
            if found:
                is_right(steps, OUT, found, bad, fairness)


def test_philosophers_who_all_take_the_left_fork():
    def table(n, left_first):
        def moves(state):
            for i in range(n):
                forks = (i, (i + 1) % n) if left_first(i) else ((i + 1) % n, i)
                held = [state[f] == i for f in forks]
                after = list(state)
                if all(held):
                    after[forks[0]] = after[forks[1]] = None
                elif state[forks[sum(held)]] is None:
                    after[forks[sum(held)]] = i
                else:
                    continue
                yield i, tuple(after)

        return moves

    start = (None,) * 4

    def hungry(state):
        return not (state[0] == 0 and state[1] == 0)

    stuck = table(4, lambda i: True)
    way, loop = starves(start, stuck, hungry, "strong")
    assert loop == [] and way[-1][1] == (0, 1, 2, 3)
    one_other = table(4, lambda i: i > 0)
    steps = graph(start, one_other)
    assert starves(start, one_other, hungry, "strong") is None
    found = starves(start, one_other, hungry, "weak")
    is_right(steps, start, found, {s for s in steps if hungry(s)}, "weak")


@pytest.mark.parametrize("fairness", KINDS)
def test_every_run_that_is_found_is_a_real_one(fairness):
    rng = random.Random(8)
    for _ in range(150):
        n = rng.randrange(2, 12)
        system = random_system(rng, n, 3)
        bad = {s for s in range(n) if rng.random() < 0.7}
        steps = graph(0, system.__getitem__)
        found = starves(0, system.__getitem__, bad.__contains__, fairness)
        if found is None:
            assert trap(steps, bad & set(steps), fairness) is None
        else:
            is_right(steps, 0, found, bad, fairness)
