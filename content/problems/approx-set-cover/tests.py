import copy
import itertools
import math
import random

from _load import load_solution

mod = load_solution(__file__)
greedy_cover, lower_bound = mod.greedy_cover, mod.lower_bound


def cheapest(sets, costs):
    """The best cover, by trying all of them."""
    everything = set().union(*sets)
    return min(
        sum(costs[i] for i in some)
        for n in range(len(sets) + 1)
        for some in itertools.combinations(range(len(sets)), n)
        if set().union(*(sets[i] for i in some)) == everything
    )


def some_case(rng):
    sets = [
        {e for e in range(8) if rng.random() < 0.35} for _ in range(rng.randint(2, 7))
    ]
    return sets, [float(rng.randint(1, 9)) for _ in sets]


def test_one_set_shares_its_cost():
    chosen, price = greedy_cover([{1, 2, 3, 4}], [2.0])
    assert chosen == [0] and price == {1: 0.5, 2: 0.5, 3: 0.5, 4: 0.5}


def test_only_new_elements_count_and_pay():
    # 0.5 each for {1, 2}. Then {2, 3, 4} has two new ones: 1.5 each. {3, 4}: 2 each.
    sets, costs = [{1, 2}, {2, 3, 4}, {3, 4}], [1.0, 3.0, 4.0]
    chosen, price = greedy_cover(sets, costs)
    assert chosen == [0, 1] and price == {1: 0.5, 2: 0.5, 3: 1.5, 4: 1.5}


def test_the_first_of_equal_sets_is_taken():
    sets = [{1}, {2, 3}, {3, 4}, {1, 2, 3, 4}]
    assert greedy_cover(sets, [1.0, 2.0, 2.0, 4.0])[0] == [0, 1, 2]


def test_nothing_to_cover_costs_nothing():
    for sets in ([], [set()], [set(), set()]):
        costs = [1.0] * len(sets)
        assert greedy_cover(sets, costs) == ([], {})
        assert lower_bound(sets, costs,{}) == 0.0


def test_an_empty_set_is_never_chosen():
    assert greedy_cover([set(), {5}], [0.01, 7.0]) == ([1], {5: 7.0})


def test_the_bound_by_hand():
    # Set 2 was not chosen and is overcharged the most: 0.5 + 1.5 + 1.5 for a cost of 2.
    sets, costs = [{1, 2}, {3, 4}, {2, 3, 4}], [1.0, 3.0, 2.0]
    price = {1: 0.5, 2: 0.5, 3: 1.5, 4: 1.5}
    assert math.isclose(lower_bound(sets, costs,price), 4.0 / 1.75)


def test_the_prices_add_up_to_the_cost_of_the_choice():
    rng = random.Random(0)
    for _ in range(100):
        sets, costs = some_case(rng)
        chosen, price = greedy_cover(sets, costs)
        assert set().union(*(sets[i] for i in chosen)) == set(price)
        assert set(price) == set().union(*sets) and len(set(chosen)) == len(chosen)
        assert math.isclose(sum(price.values()), sum(costs[i] for i in chosen))


def test_the_best_cover_lies_between_the_two_numbers():
    rng = random.Random(1)
    worse = 0
    for _ in range(150):
        sets, costs = some_case(rng)
        chosen, price = greedy_cover(sets, costs)
        cost, best = sum(costs[i] for i in chosen), cheapest(sets, costs)
        bound = lower_bound(sets, costs,price)
        assert bound <= best + 1e-9 and best <= cost
        largest = max(map(len, sets))
        harmonic = sum(1 / i for i in range(1, largest + 1))
        assert cost <= harmonic * bound + 1e-9
        worse += cost > best
    assert worse > 0


def test_the_trap_costs_one_more_for_each_doubling():
    for k in range(2, 9):
        n = 2**k - 1
        sets, start = [set(range(n)), set(range(n, 2 * n))], 0
        for i in reversed(range(k)):
            part = range(start, start + 2**i)
            sets.append({*part, *(e + n for e in part)})
            start += 2**i
        chosen, price = greedy_cover(sets, [1.0] * (k + 2))
        assert chosen == list(range(2, k + 2))
        assert math.isclose(lower_bound(sets, [1.0] * (k + 2), price), 2)


def test_the_sets_stay_as_they_were():
    sets, costs = some_case(random.Random(3))
    before = copy.deepcopy((sets, costs))
    lower_bound(sets, costs,greedy_cover(sets, costs)[1])
    assert (sets, costs) == before
