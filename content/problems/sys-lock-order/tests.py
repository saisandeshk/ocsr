import random
from itertools import permutations, product

from _load import load_solution

mod = load_solution(__file__)
edges, deadlocks = mod.edges, mod.deadlocks


def take(thread, *locks):
    """The thread takes the locks in this order and gives all of them back."""
    return [(thread, "lock", x) for x in locks] + [(thread, "unlock", x) for x in locks]


def test_edges_are_pairs_of_held_and_taken():
    assert edges([]) == {} == edges(take(1, "a") + take(1, "b"))
    ab, abc = frozenset("a"), frozenset("ab")
    assert edges(take(7, "a", "b", "c")) == {
        ("a", "b"): {(7, ab)},
        ("a", "c"): {(7, abc)},
        ("b", "c"): {(7, abc)},
    }


def test_a_lock_that_was_given_back_counts_no_more():
    trace = [(1, "lock", "a"), (1, "lock", "b"), (1, "unlock", "a"), (1, "lock", "c")]
    trace += [(2, "lock", "d")]
    assert edges(trace) == {
        ("a", "b"): {(1, frozenset("a"))},
        ("b", "c"): {(1, frozenset("b"))},
    }


def test_two_threads_with_opposite_orders_can_block():
    trace = take(1, "b", "a") + take(2, "a", "b")
    assert deadlocks(trace) == [("a", "b")]
    assert deadlocks(trace + trace) == [("a", "b")]
    assert deadlocks(take(1, "a", "b") + take(2, "a", "b")) == []


def test_one_thread_alone_cannot_block_itself():
    assert deadlocks(take(1, "a", "b") + take(1, "b", "a")) == []
    assert deadlocks(take(1, "a", "b") + take(2, "b", "c") + take(1, "c", "a")) == []


def test_a_common_lock_around_makes_it_safe():
    trace = take(1, "g", "a", "b") + take(2, "g", "b", "a")
    assert deadlocks(trace) == []
    assert deadlocks(trace + take(3, "b", "a")) == [("a", "b")]


def test_a_circle_of_five_is_found_and_broken_by_one_thread():
    forks = [take(i, i, (i + 1) % 5) for i in range(5)]
    random.Random(1).shuffle(forks)
    assert deadlocks(sum(forks, [])) == [(0, 1, 2, 3, 4)]
    forks = [take(i, *sorted((i, (i + 1) % 5))) for i in range(5)]
    assert deadlocks(sum(forks, [])) == []


def test_the_direction_of_a_circle_matters():
    one = take(1, "a", "b") + take(2, "b", "c") + take(3, "c", "a")
    other = take(1, "a", "c") + take(2, "c", "b") + take(3, "b", "a")
    assert deadlocks(one) == [("a", "b", "c")]
    assert deadlocks(other) == [("a", "c", "b")]
    pairs = [("a", "b"), ("a", "b", "c"), ("a", "c"), ("a", "c", "b"), ("b", "c")]
    assert deadlocks(one + [(t + 3, *rest) for t, *rest in other]) == pairs


def test_threads_that_mix_can_be_told_apart():
    trace = [(1, "lock", "a"), (2, "lock", "c"), (1, "lock", "b"), (1, "unlock", "a")]
    trace += [(1, "unlock", "b"), (2, "lock", "b"), (2, "lock", "a")]
    assert edges(trace)["b", "a"] == {(2, frozenset("bc"))}
    assert deadlocks(trace) == [("a", "b")]


def test_random_traces_agree_with_trying_all_circles():
    rng = random.Random(12)
    found = 0
    for _ in range(60):
        locks, trace = "abcd", []
        for _ in range(rng.randint(3, 7)):
            trace += take(rng.randrange(4), *rng.sample(locks, rng.randint(2, 3)))
        seen, expected = edges(trace), []
        for n in (2, 3, 4):
            for circle in permutations(locks, n):
                pairs = list(zip(circle, circle[1:] + circle[:1]))
                if circle[0] != min(circle) or not all(p in seen for p in pairs):
                    continue
                for choice in product(*(seen[p] for p in pairs)):
                    threads = {thread for thread, _ in choice}
                    held = [lock for _, some in choice for lock in some]
                    if len(threads) == n and len(set(held)) == len(held):
                        expected.append(circle)
                        break
        assert deadlocks(trace) == sorted(expected)
        found += len(expected)
    assert found > 20
