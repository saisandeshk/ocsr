import random
from itertools import combinations

from _load import load_solution

split_layers = load_solution(__file__).split_layers


def slowest(costs, stages):
    """The cost of the slowest stage, after a look whether the cuts
    are allowed at all."""
    sizes = split_layers(list(costs), stages)
    assert len(sizes) == stages, "one number for each stage"
    assert min(sizes) >= 1, "every stage has a layer"
    assert sum(sizes) == len(costs), "every layer has a stage"
    at, sums = 0, []
    for n in sizes:
        sums.append(sum(costs[at : at + n]))
        at += n
    return max(sums)


def by_trying(costs, stages):
    n = len(costs)
    cuts = ((0, *inner, n) for inner in combinations(range(1, n), stages - 1))
    return min(max(sum(costs[a:b]) for a, b in zip(c, c[1:])) for c in cuts)


def test_equal_layers_are_shared_out_evenly():
    assert split_layers([4] * 12, 4) == [3, 3, 3, 3]


def test_a_single_stage_takes_everything():
    assert split_layers([3, 1, 2], 1) == [3]


def test_a_layer_for_each_stage():
    assert split_layers([1, 9, 1, 1], 4) == [1, 1, 1, 1]


def test_no_stage_is_empty_beside_one_huge_layer():
    assert slowest([100, 1, 1, 1], 3) == 100
    assert slowest([1, 1, 1, 100], 3) == 100


def test_equal_numbers_of_layers_are_not_enough():
    # Two layers each would cost 11.
    assert slowest([1, 1, 5, 6, 1, 2], 3) == 7


def test_random_models_against_every_way_to_cut():
    rng = random.Random(0)
    for _ in range(300):
        costs = [rng.randint(1, 12) for _ in range(rng.randint(1, 9))]
        stages = rng.randint(1, len(costs))
        assert slowest(costs, stages) == by_trying(costs, stages), (costs, stages)


def test_thousands_of_layers():
    rng = random.Random(1)
    costs = [rng.randint(1, 1000) for _ in range(3000)]
    best = slowest(costs, 64)
    assert sum(costs) / 64 <= best <= sum(costs) / 64 + 1000


def test_the_list_of_costs_is_left_as_it_was():
    costs = [3, 1, 2, 5]
    split_layers(costs, 2)
    assert costs == [3, 1, 2, 5]
