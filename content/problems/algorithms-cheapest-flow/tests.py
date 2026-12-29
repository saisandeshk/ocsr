import random
import time
from itertools import permutations, product

import numpy as np
import pytest
from scipy.optimize import linear_sum_assignment

from _load import load_solution

mod = load_solution(__file__)
prices, cheapest, assign = mod.prices, mod.cheapest, mod.assign


def cost_of(edges, flow):
    return sum(units * edge[3] for units, edge in zip(flow, edges))


def is_flow(n, edges, flow, source, sink, amount):
    extra = [0] * n
    for (u, v, capacity, _), units in zip(edges, flow):
        if not 0 <= units <= capacity:
            return False
        extra[u] -= units
        extra[v] += units
    wanted = [0] * n
    wanted[source], wanted[sink] = -amount, amount
    return extra == wanted


def by_trying(n, edges, source, sink, amount):
    """The lowest cost over all flows, or None if there is none."""
    choices = product(*(range(edge[2] + 1) for edge in edges))
    flows = (f for f in choices if is_flow(n, edges, f, source, sink, amount))
    return min((cost_of(edges, f) for f in flows), default=None)


def test_prices_are_the_cheapest_ways_from_anywhere():
    edges = [(0, 1, 5, -2), (1, 2, 5, -3), (0, 2, 5, -4), (3, 0, 5, 7)]
    assert prices(4, edges, [0, 0, 0, 0]) == [0, -2, -5, 0]
    assert prices(4, edges, [0, 5, 0, 0]) == [0, -2, -4, 0]
    assert prices(4, edges, [0, 0, 0, 1]) == [0, -2, -5, -7]
    assert prices(3, [], []) == [0, 0, 0]


def test_a_circle_that_saves_money_has_no_prices():
    edges = [(0, 1, 2, 5), (0, 2, 2, 1), (2, 1, 2, 1)]
    assert prices(3, edges, [1, 0, 0]) is None
    assert prices(3, edges, [0, 1, 1]) == [-2, 0, -1]
    assert prices(3, [(0, 1, 1, 1), (1, 2, 1, 1), (2, 0, 1, -3)], [0, 0, 0]) is None
    assert prices(3, [(0, 1, 1, 1), (1, 2, 1, 1), (2, 0, 1, -2)], [0, 0, 0]) == [
        -2,
        -1,
        0,
    ]


def test_a_flow_outside_of_the_capacity_is_refused():
    for units in (-1, 3):
        with pytest.raises(ValueError):
            prices(2, [(0, 1, 2, 1)], [units])


def test_one_unit_takes_the_cheapest_path():
    edges = [(0, 1, 9, 4), (1, 3, 9, 4), (0, 2, 9, 1), (2, 3, 9, 6), (2, 1, 9, 1)]
    assert cheapest(4, edges, 0, 3, 1) == [0, 1, 1, 0, 1]
    assert cheapest(4, edges, 0, 3, 0) == [0] * 5


def test_later_units_can_push_earlier_ones_aside():
    edges = [(0, 1, 1, 1), (0, 2, 1, 5), (1, 2, 1, 1), (1, 3, 1, 5), (2, 3, 1, 1)]
    assert cheapest(4, edges, 0, 3, 1) == [1, 0, 1, 0, 1]
    assert cheapest(4, edges, 0, 3, 2) == [1, 1, 0, 1, 1]
    assert cheapest(4, edges, 0, 3, 3) is None


def test_double_edges_and_a_large_amount_are_no_problem():
    edges = [(0, 1, 10**6, 3), (0, 1, 10**6, 1), (1, 0, 5, 0), (0, 1, 7, 0)]
    begin = time.thread_time()
    assert cheapest(2, edges, 0, 1, 1_500_000) == [499_993, 10**6, 0, 7]
    assert time.thread_time() - begin < 0.5


def test_random_small_graphs_agree_with_trying_all_flows():
    rng, possible = random.Random(4), 0
    for _ in range(60):
        n = rng.randint(2, 5)
        edges = [
            (*rng.sample(range(n), 2), rng.randint(1, 2), rng.randint(0, 6))
            for _ in range(7)
        ]
        amount = rng.randint(1, 3)
        flow, best = (
            cheapest(n, edges, 0, n - 1, amount),
            by_trying(n, edges, 0, n - 1, amount),
        )
        assert (flow is None) == (best is None)
        if flow is not None:
            assert is_flow(n, edges, flow, 0, n - 1, amount)
            assert cost_of(edges, flow) == best
            p = prices(n, edges, flow)
            for (u, v, capacity, cost), units in zip(edges, flow):
                assert units == capacity or p[v] <= p[u] + cost
                assert units == 0 or p[u] <= p[v] - cost
            possible += 1
    assert possible > 20


def test_assign_agrees_with_all_orders():
    rng = random.Random(5)
    assert assign([]) == [] and assign([[-3]]) == [0]
    for _ in range(30):
        n = rng.randint(2, 5)
        costs = [[rng.randint(-9, 9) for _ in range(n)] for _ in range(n)]
        jobs = assign(costs)
        assert sorted(jobs) == list(range(n))
        totals = [
            sum(costs[i][j] for i, j in enumerate(p)) for p in permutations(range(n))
        ]
        assert sum(costs[i][j] for i, j in enumerate(jobs)) == min(totals)


def test_sixty_workers_get_the_best_jobs_in_a_second():
    costs = np.random.default_rng(6).integers(0, 1000, (60, 60))
    begin = time.thread_time()
    jobs = assign(costs.tolist())
    assert time.thread_time() - begin < 3
    assert costs[range(60), jobs].sum() == costs[linear_sum_assignment(costs)].sum()
