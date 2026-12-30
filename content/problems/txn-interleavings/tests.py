import random
import time

from _load import load_solution

mod = load_solution(__file__)
explore = mod.explore


def key(**shared):
    return tuple(sorted(shared.items()))


def replay(shared, programs, way):
    """Runs one schedule and returns the state, and whether all are done."""
    shared, own, places = dict(shared), [{} for _ in programs], [0] * len(programs)
    for i in way:
        assert programs[i][places[i]](shared, own[i]) is not False
        places[i] += 1
    return tuple(sorted(shared.items())), places == [len(p) for p in programs]


def read(shared, own):
    own["x"] = shared["n"]


def write(shared, own):
    shared["n"] = own["x"] + 1


def add(shared, own):
    shared["n"] += 1


def test_a_lost_update_is_found():
    programs = [[read, write], [read, write], [read, write]]
    ends, stuck = explore({"n": 0}, programs)
    assert set(ends) == {key(n=1), key(n=2), key(n=3)} and stuck == {}
    for state, way in ends.items():
        assert replay({"n": 0}, programs, way) == (state, True)


def test_one_step_leaves_no_room_for_it():
    ends, stuck = explore({"n": 5}, [[add], [add], [add, add]])
    assert set(ends) == {key(n=9)} and stuck == {}


def test_who_waits_for_whom():
    def lock(name):
        def step(shared, own):
            if shared[name]:
                return False
            shared[name] = True

        return step

    def free(name):
        return lambda shared, own: shared.update({name: False})

    start = {"a": False, "b": False}
    one = [lock("a"), lock("b"), free("a"), free("b")]
    two = [lock("b"), lock("a"), free("b"), free("a")]
    ends, stuck = explore(start, [one, one])
    assert set(ends) == {key(a=False, b=False)} and stuck == {}
    ends, stuck = explore(start, [one, two])
    assert set(ends) == {key(a=False, b=False)}
    assert set(stuck) == {key(a=True, b=True)}
    ((state, way),) = stuck.items()
    assert sorted(way) == [0, 1] and replay(start, [one, two], way) == (state, False)


def test_a_step_that_waits_forever():
    def never(shared, own):
        return False

    ends, stuck = explore({"n": 0}, [[add, never], [add]])
    assert ends == {} and set(stuck) == {key(n=2)}
    assert len(stuck[key(n=2)]) == 2


def test_a_step_that_returns_nothing_or_zero_has_gone_well():
    def zero(shared, own):
        shared["n"] += 1
        return 0

    assert set(explore({"n": 0}, [[zero, add]])[0]) == {key(n=2)}


def test_programs_without_steps():
    assert explore({"n": 3}, []) == ({key(n=3): ()}, {})
    assert explore({"n": 3}, [[], []]) == ({key(n=3): ()}, {})
    # The names in a key are sorted, wherever they stand in the dictionary.
    assert explore({"b": 1, "a": 2}, [[]]) == ({(("a", 2), ("b", 1)): ()}, {})


def test_nothing_that_is_passed_in_changes():
    shared, programs = {"n": 0}, [[read, write], [add]]
    explore(shared, programs)
    assert shared == {"n": 0} and programs == [[read, write], [add]]


def test_the_memory_of_a_program_belongs_to_the_state():
    # Both ways lead to n = 1 in the middle, and only the memories differ.
    def remember(shared, own):
        own["seen"] = shared["n"]

    def tell(shared, own):
        shared["told"] = own["seen"]

    ends, _ = explore({"n": 0, "told": -1}, [[remember, tell], [add]])
    assert set(ends) == {key(n=1, told=0), key(n=1, told=1)}


def test_random_programs_against_all_schedules():
    rng = random.Random(4)

    def step(kind, name, number):
        def load(shared, own):
            own[name] = shared[name]

        def store(shared, own):
            shared[name] = own.get(name, 0) * 2 + number

        def wait(shared, own):
            return None if shared[name] % 3 != number else False

        return {"load": load, "store": store, "wait": wait}[kind]

    def schedules(left):
        if not any(left):
            yield ()
        for i, n in enumerate(left):
            if n:
                for rest in schedules(left[:i] + [n - 1] + left[i + 1 :]):
                    yield (i, *rest)

    for _ in range(40):
        programs = [
            [
                step(
                    rng.choice(["load", "store", "store", "wait"]),
                    rng.choice("ab"),
                    rng.randrange(3),
                )
                for _ in range(rng.randrange(1, 4))
            ]
            for _ in range(3)
        ]
        start = {"a": 1, "b": 2}
        want_ends, want_stuck = set(), set()
        for order in schedules([len(p) for p in programs]):
            shared, own, places = dict(start), [{} for _ in programs], [0] * 3
            for i in order:
                if programs[i][places[i]](shared, own[i]) is False:
                    break
                places[i] += 1
            else:
                want_ends.add(tuple(sorted(shared.items())))
                continue
            free = [
                i
                for i, p in enumerate(programs)
                if places[i] < len(p)
                and p[places[i]](dict(shared), dict(own[i])) is not False
            ]
            if not free:
                want_stuck.add(tuple(sorted(shared.items())))
        ends, stuck = explore(start, programs)
        assert set(ends) == want_ends and set(stuck) == want_stuck
        for found, done in ((ends, True), (stuck, False)):
            for state, way in found.items():
                assert replay(start, programs, way) == (state, done)


def test_long_programs_with_few_states():
    def count(name):
        return lambda shared, own: shared.update({name: shared[name] + 1})

    began = time.thread_time()
    ends, stuck = explore({"a": 0, "b": 0}, [[count("a")] * 40, [count("b")] * 40])
    assert list(ends) == [key(a=40, b=40)] and stuck == {}
    assert time.thread_time() - began < 0.5
