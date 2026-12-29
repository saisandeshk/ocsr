import itertools
import random

from _load import load_solution

mod = load_solution(__file__)
to_graph, to_assignment = mod.to_graph, mod.to_assignment


def fulfilled(clauses, values):
    return sum(any(values[abs(x)] == (x > 0) for x in c) for c in clauses)


def most_fulfilled(clauses):
    names = sorted({abs(x) for c in clauses for x in c})
    return max(
        fulfilled(clauses, dict(zip(names, bits)))
        for bits in itertools.product([False, True], repeat=len(names))
    )


def largest(n, edges):
    """The largest group without an edge, by trying all of them."""
    near = [0] * n
    for i, j in edges:
        near[i] |= 1 << j
        near[j] |= 1 << i
    best = 0
    for group in range(1 << n):
        if group.bit_count() > best.bit_count():
            if not any(group >> i & 1 and near[i] & group for i in range(n)):
                best = group
    return [i for i in range(n) if best >> i & 1]


def some_clauses(rng, count):
    return [
        tuple(rng.choice([-1, 1]) * rng.randint(1, 3) for _ in range(rng.randint(1, 3)))
        for _ in range(count)
    ]


def test_one_clause_becomes_a_group_that_is_all_connected():
    assert to_graph([(1, 2, 3)]) == (3, {(0, 1), (0, 2), (1, 2)})


def test_opposites_in_different_clauses_are_connected():
    assert to_graph([(1,), (2,), (-1,)]) == (3, {(0, 2)})


def test_the_same_literal_in_two_clauses_is_not_a_contradiction():
    assert to_graph([(1, 2), (2, 1)]) == (4, {(0, 1), (2, 3)})


def test_clauses_of_different_lengths_keep_the_numbers_in_order():
    n, edges = to_graph([(4,), (1, -4, 2), (-2, 4)])
    assert n == 6
    # 0: 4 | 1: 1, 2: -4, 3: 2 | 4: -2, 5: 4
    assert edges == {(1, 2), (1, 3), (2, 3), (4, 5), (0, 2), (2, 5), (3, 4)}


def test_a_literal_twice_in_a_clause_has_two_points():
    assert to_graph([(1, 1), (2, -2)]) == (4, {(0, 1), (2, 3)})


def test_nothing_to_fulfill_is_an_empty_graph():
    assert to_graph([]) == (0, set()) and to_assignment([], []) == {}


def test_the_chosen_literals_come_true():
    clauses = [(1, 2), (-1, 3), (-3, -4)]
    assert to_assignment(clauses, [3, 0, 5]) == {1: True, 2: False, 3: True, 4: False}
    assert to_assignment(clauses, {2, 1}) == {1: False, 2: True, 3: False, 4: False}


def test_the_largest_group_counts_the_clauses_that_go_together():
    rng = random.Random(5)
    seen = set()
    for _ in range(60):
        clauses = some_clauses(rng, rng.randint(2, 5))
        chosen = largest(*to_graph(clauses))
        want = most_fulfilled(clauses)
        seen.add(want == len(clauses))
        assert len(chosen) == want
        assert fulfilled(clauses, to_assignment(clauses, chosen)) == want
    assert seen == {True, False}


def test_a_contradiction_leaves_one_clause_out():
    clauses = [(1, 2), (1, -2), (-1, 2), (-1, -2)]
    assert len(largest(*to_graph(clauses))) == 3
