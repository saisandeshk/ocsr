from functools import cache
from itertools import combinations

import numpy as np

from _load import load_solution

questions = load_solution(__file__).questions


def best_of_all_plans(p):
    """The average for the best plan, by trying every way to divide every group."""

    @cache
    def cost(group):
        if len(group) == 1:
            return 0.0
        first, rest = group[0], group[1:]
        ways = []
        for r in range(len(rest)):
            for others in combinations(rest, r):
                left = (first, *others)
                ways.append(cost(left) + cost(tuple(i for i in group if i not in left)))
        return sum(p[i] for i in group) + min(ways)

    return cost(tuple(range(len(p))))


def test_equal_cases_are_halved_again_and_again():
    for q in (1, 2, 3, 5):
        assert np.isclose(questions(np.full(2**q, 0.5**q)), q), q


def test_powers_of_one_half_by_hand():
    # 1, 2, 3 and 3 questions: 0.5 + 0.5 + 0.375 + 0.375.
    got = questions(np.array([0.125, 0.5, 0.125, 0.25]))
    assert np.isclose(got, 1.75) and isinstance(got, float)


def test_three_equal_cases():
    # One of them is found with one question, the two others need two.
    assert np.isclose(questions(np.full(3, 1 / 3)), 5 / 3)


def test_one_case_needs_no_question():
    assert questions(np.array([1.0])) == 0 and questions(np.array([0.0, 1.0, 0.0])) == 0


def test_cases_that_never_happen_cost_nothing():
    assert np.isclose(questions(np.array([0.5, 0.0, 0.5, 0.0])), 1)


def test_no_other_plan_is_better():
    rng = np.random.default_rng(0)
    for K in (2, 3, 4, 5, 6):
        for _ in range(4):
            p = rng.dirichlet(np.full(K, 0.7))
            assert np.isclose(questions(p), best_of_all_plans(p)), p


def test_between_the_entropy_and_one_more():
    rng = np.random.default_rng(1)
    for K in (2, 10, 300):
        p = rng.dirichlet(np.ones(K))
        H = -np.sum(p * np.log2(p))
        assert H - 1e-9 <= questions(p) < H + 1, K


def test_the_order_plays_no_part_and_nothing_changes():
    p = np.array([0.4, 0.1, 0.3, 0.2])
    assert np.isclose(questions(p), questions(p[::-1])) and p.tolist() == [
        0.4,
        0.1,
        0.3,
        0.2,
    ]
