import copy
import itertools
import random

from _load import load_solution

mod = load_solution(__file__)
propagate, solve, follows = mod.propagate, mod.solve, mod.follows


def fulfills(clauses, values):
    """Whether every clause has a literal that is true. An open variable is neither."""
    return all(any(values.get(abs(x)) == (x > 0) for x in c) for c in clauses)


def by_table(clauses, n):
    """All values of the variables 1 to n that make every clause true."""
    rows = itertools.product([False, True], repeat=n)
    tables = (dict(zip(range(1, n + 1), row)) for row in rows)
    return [t for t in tables if fulfills(clauses, t)]


def random_clauses(rng, n, many, longest=3):
    return [
        tuple(
            v * rng.choice([1, -1])
            for v in rng.sample(range(1, n + 1), rng.randint(1, longest))
        )
        for _ in range(many)
    ]


def pigeons(birds, holes):
    """Every bird has a hole, and no two birds share one."""
    at = [[b * holes + h + 1 for h in range(holes)] for b in range(birds)]
    pairs = itertools.combinations(at, 2)
    return [*map(tuple, at), *((-x, -y) for a, b in pairs for x, y in zip(a, b))]


def queens(n):
    """One queen in each row of a board, and none that attacks another one."""
    cells = list(itertools.product(range(n), repeat=2))
    at = {cell: i + 1 for i, cell in enumerate(cells)}
    clauses = [tuple(at[r, c] for c in range(n)) for r in range(n)]
    for (r, c), (s, d) in itertools.combinations(cells, 2):
        if r == s or c == d or abs(r - s) == abs(c - d):
            clauses.append((-at[r, c], -at[s, d]))
    return clauses


def test_a_clause_with_one_literal_is_a_fact():
    assert propagate([(3,), (-5,)], {}) == ([], {3: True, 5: False})


def test_a_fact_shortens_or_fulfills_other_clauses():
    left, known = propagate([(1,), (-1, 2, 3), (1, 4), (-4, 5)], {})
    assert left == [(2, 3), (-4, 5)] and known == {1: True}


def test_one_conclusion_leads_to_the_next():
    chain = [(-i, i + 1) for i in range(1, 60)]
    want = {i: True for i in range(1, 61)}
    assert propagate([(1,), *chain], {}) == ([], want)
    assert propagate([*chain[::-1], (1,)], {}) == ([], want)


def test_what_is_known_already_counts():
    known = {1: False}
    assert propagate([(1, 2), (3, 4)], known) == ([(3, 4)], {1: False, 2: True})
    assert propagate([(1,)], known) is None and known == {1: False}


def test_a_contradiction_shows_after_some_steps():
    assert propagate([(1,), (-1, 2), (-2, 3), (-3, -1)], {}) is None
    assert propagate([(2,), (-2,)], {}) is None and propagate([()], {}) is None
    assert propagate([], {}) == ([], {})


def test_a_guess_is_taken_back_if_it_was_wrong():
    # If 1 is true, there is no value for 2. If 3 is true as well, none for 4.
    clauses = [(-1, 2), (-1, -2), (1, 3, 4), (1, -3, 4), (1, 3, -4)]
    found = solve(clauses)
    assert found[1] is False and found[3] is found[4] is True
    every = [(a, b * 2) for a in (1, -1) for b in (1, -1)]
    assert solve(every) is None and solve(every[:3]) is not None
    assert solve([]) == {} and solve([()]) is None


def test_random_clauses_agree_with_the_whole_table():
    rng = random.Random(0)
    solvable = 0
    for _ in range(300):
        clauses = random_clauses(rng, 7, rng.randint(5, 25))
        before, rows = copy.deepcopy(clauses), by_table(clauses, 7)
        found = solve(clauses)
        assert (found is not None) == bool(rows)
        assert found is None or fulfills(clauses, found)
        assert clauses == before
        solvable += bool(rows)
    assert 50 < solvable < 250


def test_conclusions_are_true_in_every_solution():
    rng = random.Random(1)
    for _ in range(200):
        clauses = random_clauses(rng, 6, 9)
        rows, state = by_table(clauses, 6), propagate(clauses, {})
        if state is None:
            assert rows == []
            continue
        left, known = state
        assert all(len(c) > 1 and not {abs(x) for x in c} & set(known) for c in left)
        assert all(row[v] == is_true for row in rows for v, is_true in known.items())


def test_a_claim_follows_if_nothing_speaks_against_it():
    rules = [(-1, 2), (-2, 3)]
    assert follows(rules, (-1, 3)) and not follows(rules, (-3, 1))
    assert follows(rules, (1, -1)) and not follows(rules, (2,))
    assert follows([(1,), (-1,)], (9,)) and not follows([], (9,))


def test_claims_agree_with_the_whole_table():
    rng = random.Random(2)
    yes = 0
    for _ in range(300):
        clauses, claim = random_clauses(rng, 6, 8), random_clauses(rng, 6, 1)[0]
        want = all(fulfills([claim], row) for row in by_table(clauses, 6))
        assert follows(clauses, claim) == want
        yes += want
    assert 50 < yes < 250


def test_six_birds_do_not_fit_into_five_holes():
    assert solve(pigeons(6, 5)) is None
    assert fulfills(pigeons(5, 5), solve(pigeons(5, 5)))


def test_eight_queens_on_a_board():
    clauses = queens(8)
    found = solve(clauses)
    assert fulfills(clauses, found) and sum(found.values()) == 8
    assert solve(queens(3)) is None
