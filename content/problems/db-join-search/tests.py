import random
import time
from itertools import combinations, permutations

import pytest

from _load import load_solution

mod = load_solution(__file__)
rows, price, best_plan = mod.rows, mod.price, mod.best_plan

TABLES = {"a": 100, "b": 2000, "c": 50, "d": 1000}
JOINS = {("a", "b"): 0.001, ("c", "b"): 0.01, ("d", "c"): 0.1}


def leaves(plan):
    return [plan] if isinstance(plan, str) else leaves(plan[0]) + leaves(plan[1])


def check(tables, joins, plan, left_deep=False):
    """All tables once, no cross product, and the shape that was asked for."""
    assert sorted(leaves(plan)) == sorted(tables)
    pairs = {frozenset(pair) for pair in joins}

    def look(plan):
        if isinstance(plan, str):
            return
        left, right = plan
        assert not left_deep or isinstance(right, str)
        assert any(
            frozenset((x, y)) in pairs for x in leaves(left) for y in leaves(right)
        )
        look(left)
        look(right)

    look(plan)


def all_plans(names, joins):
    """Every plan without a cross product, one of the two for each swap of the sides."""
    if len(names) == 1:
        yield names[0]
    first, *others = names
    for size in range(len(others)):
        for some in combinations(others, size):
            left = (first, *some)
            right = tuple(t for t in others if t not in some)
            if any((x, y) in joins or (y, x) in joins for x in left for y in right):
                for p in all_plans(left, joins):
                    for q in all_plans(right, joins):
                        yield p, q


def random_query(rng, n, extra):
    names = [f"t{i}" for i in range(n)]
    tables = {t: rng.choice([3, 40, 500, 6000, 70000]) for t in rng.sample(names, n)}
    joins = {}
    for i in range(1, n):
        joins[names[i], names[rng.randrange(i)]] = 10 ** -rng.uniform(0, 5)
    for a, b in rng.sample(list(combinations(names, 2)), extra):
        if (b, a) not in joins:
            joins[a, b] = 10 ** -rng.uniform(0, 5)
    return tables, joins


def test_rows_of_a_group_use_the_conditions_inside_it():
    assert (
        rows(TABLES, JOINS, {"a"}) == 100 and type(rows(TABLES, JOINS, {"a"})) is float
    )
    assert rows(TABLES, JOINS, {"b", "a"}) == pytest.approx(200)
    assert rows(TABLES, JOINS, {"a", "c"}) == pytest.approx(5000)
    assert rows(TABLES, JOINS, set("abcd")) == pytest.approx(
        100 * 2000 * 50 * 1000 * 1e-6
    )


def test_the_price_adds_up_all_results():
    assert price(TABLES, JOINS, "b") == 0
    assert price(TABLES, JOINS, ("a", "b")) == pytest.approx(200)
    assert price(TABLES, JOINS, ((("a", "b"), "c"), "d")) == pytest.approx(
        200 + 100 + 10000
    )
    assert price(TABLES, JOINS, (("b", "a"), ("d", "c"))) == pytest.approx(
        200 + 5000 + 10000
    )
    assert price(TABLES, JOINS, (("a", "c"), "b")) == pytest.approx(5000 + 100)


def test_the_best_plan_for_a_chain_of_four():
    before = dict(TABLES), dict(JOINS)
    cost, plan = best_plan(TABLES, JOINS)
    check(TABLES, JOINS, plan)
    assert cost == pytest.approx(10300) and price(TABLES, JOINS, plan) == pytest.approx(
        cost
    )
    assert (TABLES, JOINS) == before


def test_very_small_queries_have_a_plan():
    assert best_plan({"x": 7}, {}) == (0.0, "x")
    cost, plan = best_plan({"x": 7, "y": 10}, {("y", "x"): 0.5})
    assert cost == pytest.approx(35) and plan in (("x", "y"), ("y", "x"))


def test_no_plan_is_better_than_the_best_one():
    rng = random.Random(1)
    for n in (3, 4, 5, 6):
        for extra in (0, 2):
            tables, joins = random_query(rng, n, extra)
            cost, plan = best_plan(tables, joins)
            check(tables, joins, plan)
            assert price(tables, joins, plan) == pytest.approx(cost)
            least = min(
                price(tables, joins, p) for p in all_plans(tuple(tables), joins)
            )
            assert cost == pytest.approx(least)


def test_left_deep_plans_can_be_worse():
    tables = {"a": 100, "b": 10**7, "c": 10**6, "d": 100}
    joins = {("a", "b"): 1e-6, ("b", "c"): 1e-5, ("c", "d"): 1e-5}
    assert best_plan(tables, joins)[0] == pytest.approx(1000 + 1000 + 10)
    assert best_plan(tables, joins, left_deep=True)[0] == pytest.approx(
        1000 + 10**4 + 10
    )
    rng = random.Random(2)
    for _ in range(12):
        tables, joins = random_query(rng, 5, 1)
        cost, plan = best_plan(tables, joins, left_deep=True)
        check(tables, joins, plan, left_deep=True)
        costs = []
        for order in permutations(tables):
            seen, total = {order[0]}, 0
            for t in order[1:]:
                if not any((s, t) in joins or (t, s) in joins for s in seen):
                    break
                seen.add(t)
                total += rows(tables, joins, seen)
            else:
                costs.append(total)
        assert cost == pytest.approx(min(costs))


def test_a_cross_product_is_never_chosen():
    tables, joins = (
        {"a": 2, "big": 10**9, "c": 3},
        {("a", "big"): 0.5, ("big", "c"): 0.5},
    )
    cost, plan = best_plan(tables, joins)
    check(tables, joins, plan)
    assert price(tables, joins, (("a", "c"), "big")) < cost


@pytest.mark.parametrize("shape", ["star", "chain", "everything"])
def test_thirteen_tables_in_a_moment(shape):
    names = [f"t{i}" for i in range(13)]
    pairs = {
        "star": [(names[0], t) for t in names[1:]],
        "chain": list(zip(names, names[1:])),
        "everything": list(combinations(names, 2)),
    }[shape]
    tables = {t: 1000.0 + i for i, t in enumerate(names)}
    joins = {pair: 0.5 if shape == "everything" else 0.001 for pair in pairs}
    begin = time.thread_time()
    cost, plan = best_plan(tables, joins)
    assert time.thread_time() - begin < 6
    check(tables, joins, plan)
    assert price(tables, joins, plan) == pytest.approx(cost)
