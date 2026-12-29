import math
import random
import time
from itertools import permutations

from _load import load_solution

mod = load_solution(__file__)
explain, Op = mod.explain, mod.Op


def is_right(ops, order, initial=None):
    if sorted(order) != list(range(len(ops))):
        return False
    for place, i in enumerate(order):
        if any(ops[j].end < ops[i].start for j in order[place + 1 :]):
            return False
    value = initial
    for i in order:
        if ops[i].kind == "write":
            value = ops[i].value
        elif ops[i].value != value:
            return False
    return True


def history(rng, clients, n, unfinished=0.0):
    """What several clients see of a true single copy."""
    ops, free, value = [], [0.0] * clients, None
    moments = []
    for i in range(n):
        c = min(range(clients), key=lambda c: free[c])
        start = free[c] + rng.random()
        end = start + rng.uniform(0.5, 5)
        moments.append((rng.uniform(start, end), start, end, rng.random() < 0.5))
        free[c] = end
    for moment, start, end, is_write in sorted(moments):
        if is_write:
            value = rng.randrange(10)
            end = math.inf if rng.random() < unfinished else end
        ops.append(Op(start, end, "write" if is_write else "read", value))
    rng.shuffle(ops)
    return ops


def test_nothing_happened_or_one_operation():
    assert explain([]) == []
    assert explain([Op(0, 1, "read", None)]) == [0]
    assert explain([Op(0, 1, "read", 3)]) is None
    assert explain([Op(0, 1, "read", 3)], 3) == [0]


def test_a_finished_write_has_to_be_seen():
    assert explain([Op(0, 1, "write", 5), Op(2, 3, "read", None)]) is None
    assert explain([Op(2, 3, "read", 5), Op(0, 1, "write", 5)]) == [1, 0]
    # At the same moment, both orders are allowed.
    assert explain([Op(0, 2, "write", 5), Op(2, 3, "read", None)]) == [1, 0]


def test_a_value_does_not_come_back():
    ops = [Op(0, 9, "write", 1), Op(1, 2, "read", 1), Op(3, 4, "read", 0)]
    assert explain(ops, 0) is None
    ops[2] = Op(1.5, 4, "read", 0)
    assert explain(ops, 0) == [2, 0, 1]


def test_two_readers_have_to_agree_on_the_order_of_two_writes():
    writes = [Op(0, 9, "write", 1), Op(0, 9, "write", 2)]
    a = [Op(10, 11, "read", 1), Op(12, 13, "read", 1)]
    assert is_right(writes + a, explain(writes + a))
    a[1] = Op(12, 13, "read", 2)
    assert explain(writes + a) is None


def test_a_write_without_an_answer_may_happen_late_or_never():
    lost = Op(0, math.inf, "write", 1)
    late = [lost, Op(5, 6, "read", None), Op(100, 101, "read", 1)]
    assert explain(late) == [1, 0, 2]
    never = [lost, Op(5, 6, "read", None), Op(100, 101, "read", None)]
    assert explain(never) == [1, 2, 0]
    back = late + [Op(200, 201, "read", None)]
    assert explain(back) is None


def test_all_orders_of_small_histories():
    rng = random.Random(1)
    counts = {True: 0, False: 0}
    for _ in range(400):
        ops = history(rng, 3, 5, 0.2)
        i = rng.randrange(5)
        if ops[i].kind == "read":
            ops[i] = ops[i]._replace(value=rng.choice([op.value for op in ops]))
        possible = any(is_right(ops, order) for order in permutations(range(5)))
        order = explain(ops)
        assert is_right(ops, order) if possible else order is None
        counts[possible] += 1
    assert min(counts.values()) > 15


def test_long_histories_are_explained_quickly():
    rng = random.Random(2)
    began = time.thread_time()
    ops = history(rng, 5, 300)
    assert is_right(ops, explain(ops))
    # A value that nobody wrote, at the very end, after all possible ways.
    last = max(op.end for op in ops)
    assert explain(ops + [Op(last + 1, last + 2, "read", "?")]) is None
    assert time.thread_time() - began < 2.5
