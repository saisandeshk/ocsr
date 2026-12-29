import random
from itertools import permutations

from _load import load_solution

mod = load_solution(__file__)
outcomes, repair = mod.outcomes, mod.repair
FENCE = ("fence",)


def W(name, value=1):
    return ("store", name, value)


def R(name):
    return ("load", name)


def in_every_order(threads):
    """The results without buffers, by going through all orders of all steps."""
    order = [t for t, thread in enumerate(threads) for _ in thread]
    results = set()
    for way in set(permutations(order)):
        memory, places, loaded = {}, [0] * len(threads), [[] for _ in threads]
        for t in way:
            kind, *args = threads[t][places[t]]
            places[t] += 1
            if kind == "store":
                memory[args[0]] = args[1]
            elif kind == "load":
                loaded[t].append(memory.get(args[0], 0))
        results.add(tuple(sum(loaded, [])))
    return results


def test_one_thread_sees_its_own_stores_in_order():
    program = [
        [R("x"), W("x", 1), W("y", 5), W("x", 2), R("x"), R("y"), W("x", 3), R("x")]
    ]
    assert outcomes(program) == outcomes(program, buffers=False) == {(0, 2, 5, 3)}
    assert repair(program) == []
    assert outcomes([[], []]) == {()}


def test_without_buffers_all_orders_are_found():
    rng = random.Random(3)
    for _ in range(30):
        threads = [
            [
                rng.choice([W(v, rng.randint(1, 3)), R(v), FENCE])
                for v in rng.choices("xy", k=k)
            ]
            for k in rng.choice([(3, 3), (4, 2), (2, 2, 2), (1, 3, 2)])
        ]
        assert outcomes(threads, buffers=False) == in_every_order(threads)


def test_with_buffers_both_threads_can_read_zero():
    crossed = [[W("x"), R("y")], [W("y"), R("x")]]
    assert outcomes(crossed, buffers=False) == {(0, 1), (1, 0), (1, 1)}
    assert outcomes(crossed) == {(0, 0), (0, 1), (1, 0), (1, 1)}


def test_a_fence_in_one_thread_is_not_enough():
    first, second = [W("x"), R("y")], [W("y"), R("x")]
    fenced = [[W("x"), FENCE, R("y")], [W("y"), FENCE, R("x")]]
    assert (0, 0) in outcomes([fenced[0], second])
    assert (0, 0) in outcomes([first, fenced[1]])
    assert outcomes(fenced) == {(0, 1), (1, 0), (1, 1)}
    assert outcomes([[W("x"), R("y"), FENCE], second]) == outcomes([first, second])


def test_stores_leave_the_buffer_in_their_order():
    message = [[W("data", 7), W("ready")], [R("ready"), R("data")]]
    assert outcomes(message) == {(0, 0), (0, 7), (1, 7)}
    assert outcomes([[W("x", 1), W("x", 2)], [R("x"), R("x")]]) == {
        (0, 0), (0, 1), (0, 2), (1, 1), (1, 2), (2, 2)
    }  # fmt: skip


def test_a_thread_can_read_its_own_store_before_the_others_see_it():
    threads = [[W("x"), R("x"), R("y")], [W("y"), R("y"), R("x")]]
    assert (1, 0, 1, 0) in outcomes(threads)
    assert (1, 0, 1, 0) not in outcomes(threads, buffers=False)
    assert all(result[0] == result[2] == 1 for result in outcomes(threads))


def test_two_readers_agree_on_the_order_of_two_writers():
    threads = [[W("x")], [W("y")], [R("x"), R("y")], [R("y"), R("x")]]
    assert outcomes(threads) == outcomes(threads, buffers=False)
    assert (1, 0, 1, 0) not in outcomes(threads)


def test_repair_finds_the_two_fences_of_the_crossed_program():
    assert repair([[W("x"), R("y")], [W("y"), R("x")]]) == [(0, 1), (1, 1)]
    assert repair([[W("data", 7), W("ready")], [R("ready"), R("data")]]) == []


def test_repair_puts_the_fence_at_the_first_place_that_works():
    threads = [[W("x"), W("z"), R("z"), R("y")], [], [R("w"), W("y"), R("x"), R("w")]]
    before = [list(thread) for thread in threads]
    assert repair(threads) == [(0, 1), (2, 2)]
    assert threads == before


def test_three_threads_in_a_circle_need_three_fences():
    circle = [[W("x"), R("y")], [W("y"), R("z")], [W("z"), R("x")]]
    assert (0, 0, 0) in outcomes(circle)
    assert repair(circle) == [(0, 1), (1, 1), (2, 1)]
