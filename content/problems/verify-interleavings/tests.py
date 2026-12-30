import inspect
import itertools
import random

from _load import load_solution

mod = load_solution(__file__)
reachable, find = mod.reachable, mod.find


def put(name, value):
    return lambda m: {**m, name: value}


def add(name, much=1):
    return lambda m: {**m, name: m[name] + much}


def wait(condition):
    return lambda m: m if condition(m) else None


def never(places, memory):
    return False


def by_orders(threads, memory):
    """The same situations, from all orders of the steps, the short ones first."""
    found = {}
    for n in range(sum(map(len, threads)) + 1):
        for way in itertools.product(range(len(threads)), repeat=n):
            places, now = [0] * len(threads), memory
            for t in way:
                if places[t] == len(threads[t]):
                    break
                now = threads[t][places[t]](now)
                if now is None:
                    break
                places[t] += 1
            else:
                key = tuple(places), tuple(sorted(now.items()))
                found.setdefault(key, way)
    return found


def exclusion(*entries):
    """Threads that go through an entry, then through a part in which only one may be,
    and then give their flag back. Returns the threads and the bad situation."""
    threads = [[*entry, put(f"flag{t}", 0)] for t, entry in enumerate(entries)]
    inside = tuple(len(entry) for entry in entries)
    return threads, lambda places, memory: places == inside


def test_a_single_thread_has_one_way():
    got = list(reachable([[add("n"), add("n")]], {"n": 0}))
    assert got == [
        ((0,), {"n": 0}, ()),
        ((1,), {"n": 1}, (0,)),
        ((2,), {"n": 2}, (0, 0)),
    ]


def test_two_threads_meet_in_the_same_situation():
    got = list(reachable([[add("n")], [add("n")]], {"n": 0}))
    assert got == [
        ((0, 0), {"n": 0}, ()),
        ((1, 0), {"n": 1}, (0,)),
        ((0, 1), {"n": 1}, (1,)),
        ((1, 1), {"n": 2}, (0, 1)),
    ]


def test_the_same_places_with_another_memory_are_another_situation():
    ends = [
        m
        for p, m, _ in reachable([[put("x", 1)], [put("x", 2)]], {"x": 0})
        if p == (1, 1)
    ]
    assert ends == [{"x": 2}, {"x": 1}]


def test_two_threads_that_count_can_lose_one():
    def thread(t):
        return [
            lambda m: {**m, f"r{t}": m["n"]},
            lambda m: {**m, "n": m[f"r{t}"] + 1},
        ]

    threads, memory = [thread(0), thread(1)], {"n": 0, "r0": 0, "r1": 0}
    got = find(threads, memory, lambda p, m: p == (2, 2) and m["n"] != 2)
    assert got == ("bad", (0, 1, 0, 1))
    assert find(threads, memory, lambda p, m: p == (2, 2) and m["n"] == 0) is None


def test_two_locks_in_another_order_get_stuck():
    def lock(name):
        return lambda m: {**m, name: 1} if m[name] == 0 else None

    free = {"a": 0, "b": 0}
    one = [lock("a"), lock("b"), put("b", 0), put("a", 0)]
    other = [lock("b"), lock("a"), put("a", 0), put("b", 0)]
    assert find([one, other], free, never) == ("stuck", (0, 1))
    assert find([one, one], free, never) is None


def test_asking_first_and_then_taking_lets_both_in():
    def entry(t):
        return [wait(lambda m: m[f"flag{1 - t}"] == 0), put(f"flag{t}", 1)]

    threads, bad = exclusion(entry(0), entry(1))
    assert find(threads, {"flag0": 0, "flag1": 0}, bad) == ("bad", (0, 1, 0, 1))


def test_taking_first_and_then_asking_can_stop_both():
    def entry(t):
        return [put(f"flag{t}", 1), wait(lambda m: m[f"flag{1 - t}"] == 0)]

    threads, bad = exclusion(entry(0), entry(1))
    assert find(threads, {"flag0": 0, "flag1": 0}, bad) == ("stuck", (0, 1))


def test_giving_way_to_the_other_one_works():
    def entry(t):
        return [
            put(f"flag{t}", 1),
            put("turn", 1 - t),
            wait(lambda m: m[f"flag{1 - t}"] == 0 or m["turn"] == t),
        ]

    memory = {"flag0": 0, "flag1": 0, "turn": 0}
    threads, bad = exclusion(entry(0), entry(1))
    assert find(threads, memory, bad) is None
    # With the first two steps the other way around, it does not.
    threads, bad = exclusion(*([b, a, c] for a, b, c in (entry(0), entry(1))))
    assert find(threads, memory, bad)[0] == "bad"


def test_a_waiting_thread_goes_on_when_it_can():
    threads = [[wait(lambda m: m["x"] == 1), put("y", 5)], [put("x", 1)]]
    ways = [way for _, _, way in reachable(threads, {"x": 0, "y": 0})]
    assert ways == [(), (1,), (1, 0), (1, 0, 0)]
    assert find(threads, {"x": 0, "y": 0}, never) is None
    assert find(threads[:1], {"x": 0, "y": 0}, never) == ("stuck", ())


def test_bad_counts_before_stuck_and_the_beginning_counts():
    threads = [[lambda m: None]]
    assert find(threads, {}, lambda p, m: True) == ("bad", ())
    assert find(threads, {}, never) == ("stuck", ())
    assert find([[], []], {}, never) is None
    # A memory without names is a memory too. Only None says that a thread waits.
    assert find([[lambda m: m]], {}, never) is None


def test_random_threads_agree_with_trying_all_orders():
    rng = random.Random(0)
    for _ in range(60):
        threads = []
        for _ in range(rng.choice([2, 2, 3])):
            steps = []
            for _ in range(rng.randint(0, 2)):
                x, y, v = rng.choice("xy"), rng.choice("xy"), rng.randint(0, 2)
                steps.append(
                    rng.choice(
                        [
                            put(x, v),
                            add(x),
                            lambda m, x=x, y=y: {**m, x: m[y]},
                            wait(lambda m, x=x, v=v: m[x] != v),
                        ]
                    )
                )
            threads.append(steps)
        want = by_orders(threads, {"x": 0, "y": 1})
        got = [
            ((places, tuple(sorted(m.items()))), way)
            for places, m, way in reachable(threads, {"x": 0, "y": 1})
        ]
        assert got == list(want.items())


def test_billions_of_orders_and_few_situations():
    # 30! / (10!)**3 orders, which is more than five million million.
    threads = [[add("n")] * 10] * 3
    assert inspect.isgenerator(reachable(threads, {"n": 0}))
    assert sum(1 for _ in reachable(threads, {"n": 0})) == 11**3
