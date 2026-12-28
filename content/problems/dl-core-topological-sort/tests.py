import random

from _load import load_solution

build_topo_order = load_solution(__file__).build_topo_order
Value = load_solution("dl-core-graph-node").Value


def is_in_order(order):
    place = {v: i for i, v in enumerate(order)}
    return len(place) == len(order) and all(
        place[p] < place[v] for v in order for p in v._prev
    )


def test_a_value_alone():
    a = Value(1.0)
    assert build_topo_order(a) == [a]


def test_a_sum_comes_after_both():
    a, b = Value(1.0), Value(2.0)
    c = a + b
    order = build_topo_order(c)
    assert set(order) == {a, b, c}
    assert order[-1] is c


def test_a_value_that_is_used_twice_is_there_once():
    a, b = Value(2.0), Value(3.0)
    product = a * b
    total = product + a
    order = build_topo_order(total)
    assert len(order) == 4
    assert is_in_order(order)


def test_a_value_waits_for_the_longer_way():
    # a goes into the end directly, and by a detour of three steps.
    a = Value(2.0)
    far = ((a * 3).tanh() + 1) * 2
    end = a + far
    order = build_topo_order(end)
    assert is_in_order(order)
    assert order[-1] is end


def test_only_what_root_was_made_from_is_there():
    a, b = Value(1.0), Value(2.0)
    c = a + b
    later = c * 5
    assert later not in build_topo_order(c)


def test_any_graph_is_put_in_order():
    rng = random.Random(0)
    for _ in range(20):
        values = [Value(1.0) for _ in range(3)]
        for _ in range(40):
            a, b = rng.choice(values), rng.choice(values)
            values.append(a + b if rng.random() < 0.5 else a * b)
        order = build_topo_order(values[-1])
        assert is_in_order(order)
        assert order[-1] is values[-1]


def test_a_chain_of_20000_values():
    total = Value(0.0)
    terms = [Value(1.0) for _ in range(20_000)]
    for t in terms:
        total = total + t
    order = build_topo_order(total)
    assert len(order) == 40_001
    assert is_in_order(order)
