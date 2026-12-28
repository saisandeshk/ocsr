import random

from _load import load_solution

memory_through_step = load_solution(__file__).memory_through_step


def test_one_unit_on_one_gpu():
    # 160 bytes of state, 20 of weights, 7 of activations,
    # and in the backward pass 20 of gradients.
    assert memory_through_step([10], [7], 1) == [187, 207]


def test_the_state_shrinks_and_the_rest_stays():
    assert memory_through_step([10], [7], 10) == [16 + 20 + 7, 16 + 40 + 7]


def test_a_shard_is_rounded_up_for_each_unit():
    # 3 units with 5 weights on 4 GPUs: shards of 2, so 6 weights, not 15 / 4.
    assert memory_through_step([5, 5, 5], [0, 0, 0], 4) == [96 + 10] * 3 + [96 + 20] * 3


def test_activations_pile_up_and_go_away_again():
    got = memory_through_step([1, 1, 1], [100, 20, 3], 1)
    assert got == [48 + 2 + a for a in (100, 120, 123)] + [
        48 + 4 + a for a in (123, 120, 100)
    ]


def test_units_of_different_sizes():
    got = memory_through_step([4, 1, 2], [1, 1, 1], 1)
    assert got == [112 + v for v in (8 + 1, 2 + 2, 4 + 3, 8 + 3, 4 + 2, 16 + 1)]


def test_the_peak_can_lie_at_the_end_of_the_step():
    trace = memory_through_step([1000, 10, 10], [50, 50, 50], 20)
    assert trace.index(max(trace)) == 5
    even = memory_through_step([10, 10, 10], [50, 50, 50], 20)
    assert even.index(max(even)) == 3


def test_a_ledger_of_what_comes_and_goes():
    rng = random.Random(0)
    for _ in range(100):
        n, world = rng.randint(1, 7), rng.randint(1, 9)
        units, acts = (
            [rng.randint(1, 50) for _ in range(n)],
            [rng.randint(0, 99) for _ in range(n)],
        )
        held, seen = sum(16 * -(-u // world) for u in units), []
        for u, a in zip(units, acts):
            held += 2 * u + a
            seen.append(held)
            held -= 2 * u
        for u, a in zip(units[::-1], acts[::-1]):
            held += 4 * u
            seen.append(held)
            held -= 4 * u + a
        assert memory_through_step(units, acts, world) == seen


def test_whole_numbers_and_nothing_is_changed():
    units, acts = [7, 8], [9, 1]
    assert all(type(v) is int for v in memory_through_step(units, acts, 3))
    assert units == [7, 8] and acts == [9, 1]
