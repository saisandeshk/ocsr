import random
import time
from itertools import combinations, product

from _load import load_solution

mod = load_solution(__file__)
implied, is_proof, solve = mod.implied, mod.is_proof, mod.solve


def random_clauses(rng, variables, count, size=3):
    return [
        tuple(rng.choice((v, -v)) for v in rng.sample(range(1, variables + 1), size))
        for _ in range(count)
    ]


def pigeons(n, holes):
    inside = [[p * holes + h + 1 for h in range(holes)] for p in range(n)]
    clauses = [tuple(row) for row in inside]
    for h in range(holes):
        clauses += [(-a[h], -b[h]) for a, b in combinations(inside, 2)]
    return clauses


def solutions(clauses, variables):
    """All of them, by trying."""
    for values in product((False, True), repeat=variables):
        if all(any(values[abs(x) - 1] == (x > 0) for x in c) for c in clauses):
            yield values


def contradiction(clauses, clause):
    """Draws conclusions from the assumption that clause is false."""
    true = {-x for x in clause}
    while True:
        size = len(true)
        for c in clauses:
            left = [x for x in c if -x not in true]
            if not left:
                return True
            if len(left) == 1:
                true.add(left[0])
        if len(true) == size:
            return False


def check(clauses):
    """Solves, and checks the answer without the functions of the problem."""
    before = list(clauses)
    answer, evidence = solve(clauses)
    assert clauses == before
    if answer == "sat":
        assert all(any(evidence.get(abs(x)) == (x > 0) for x in c) for c in clauses)
    else:
        assert answer == "unsat" and len(evidence[-1]) == 0
        known = list(clauses)
        for clause in evidence:
            assert len({abs(x) for x in clause}) == len(clause)
            assert contradiction(known, clause)
            known.append(clause)
    return answer, evidence


def test_what_follows_by_drawing_conclusions():
    clauses = [(-1, 2), (-2, 3), (-3, -4)]
    assert implied(clauses, (-1, 3)) is True
    assert implied(clauses, (-1, -4)) and implied(clauses, (4, 1)) is False
    assert not implied(clauses, (1, 3)) and not implied(clauses, ())
    assert implied([(1,), (-1,)], ()) and implied([(5, 6)], (6, 5))


def test_something_can_be_true_without_following_directly():
    clauses = [(1, 2), (1, -2), (-1, 2), (-1, -2)]
    assert not implied(clauses, ())
    assert implied(clauses, (1,)) and implied(clauses, (-1,))


def test_a_proof_is_checked_step_by_step():
    clauses = [(1, 2), (1, -2), (-1, 2), (-1, -2)]
    assert is_proof(clauses, [(1,), ()]) is True
    assert is_proof(clauses, [(2,), (1,), ()])
    assert not is_proof(clauses, [()])
    assert not is_proof(clauses, [(1,)]) and is_proof(clauses, []) is False
    assert not is_proof(clauses[:3], [(1,), ()])
    chain = [(1, 2, 3), (1, 2, -3), (1, -2, 3), (1, -2, -3), (-1, 4), (-1, -4)]
    assert is_proof(chain, [(1, 2), (1,), ()]) and not is_proof(
        chain, [(1,), (1, 2), ()]
    )


def test_very_small_formulas_are_decided():
    assert solve([]) == ("sat", {})
    assert check([()])[0] == "unsat"
    assert check([(3,), (-3,)])[0] == "unsat"
    assert check([(1,), (-1, 2), (-2, -3)]) == ("sat", {1: True, 2: True, 3: False})
    assert check([(1, 2), (1, -2), (-1, 2), (-1, -2)])[0] == "unsat"


def test_random_formulas_agree_with_trying_everything():
    rng, answers = random.Random(1), []
    for _ in range(150):
        n = rng.randint(3, 8)
        clauses = random_clauses(rng, n, rng.randint(n, 6 * n), rng.randint(2, 3))
        answer, _ = check(clauses)
        assert answer == ("sat" if any(solutions(clauses, n)) else "unsat")
        answers.append(answer)
    assert 30 < answers.count("sat") < 120


def test_pigeons_do_not_fit_into_too_few_holes():
    for holes in (1, 2, 3, 4, 5):
        assert check(pigeons(holes + 1, holes))[0] == "unsat"
        assert check(pigeons(holes, holes))[0] == "sat"


def test_guesses_that_have_nothing_to_do_with_it():
    rng = random.Random(2)
    hidden = [tuple(x + 200 if x > 0 else x - 200 for x in c) for c in pigeons(4, 3)]
    others = [(a, a + 1, a + 2) for a in range(1, 150)]
    clauses = others + hidden
    rng.shuffle(clauses)
    begin = time.thread_time()
    assert check(clauses)[0] == "unsat"
    assert time.thread_time() - begin < 10


def test_sixty_variables_with_and_without_a_solution():
    begin, answers = time.thread_time(), []
    for seed in range(6):
        clauses = random_clauses(random.Random(seed), 60, 240 + 10 * (seed % 3))
        answers.append(check(clauses)[0])
    assert time.thread_time() - begin < 30
    assert set(answers) == {"sat", "unsat"}
