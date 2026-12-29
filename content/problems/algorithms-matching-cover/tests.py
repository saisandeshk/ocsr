import copy
import random

from _load import load_solution

mod = load_solution(__file__)
largest_matching, smallest_cover = mod.largest_matching, mod.smallest_cover


def pairs(near, partner):
    """How many pairs there are, after a look at whether they are allowed."""
    assert len(partner) == len(near)
    taken = [j for j in partner if j is not None]
    assert len(set(taken)) == len(taken)
    assert all(j is None or j in near[i] for i, j in enumerate(partner))
    return len(taken)


def covers(near, people, tasks):
    return all(i in people or j in tasks for i, js in enumerate(near) for j in js)


def every_matching(near, i=0, taken=frozenset()):
    """All matchings, as lists."""
    if i == len(near):
        yield []
        return
    for j in [None, *near[i]]:
        if j is None or j not in taken:
            for rest in every_matching(near, i + 1, taken | {j}):
                yield [j, *rest]


def some_case(rng, people, tasks, share):
    return [[j for j in range(tasks) if rng.random() < share] for _ in range(people)]


def test_people_without_conflicts_all_have_a_task():
    assert largest_matching([[2], [0], [5]]) == [2, 0, 5]


def test_nobody_and_nothing_to_do():
    assert largest_matching([]) == [] and smallest_cover([], []) == (set(), set())
    assert largest_matching([[], []]) == [None, None]
    assert smallest_cover([[], []], [None, None]) == (set(), set())


def test_somebody_has_to_move():
    assert largest_matching([[0, 1], [0]]) == [1, 0]


def test_a_long_chain_of_moves():
    # Person i can do i and i + 1, and the last one only task 0: all others move.
    n = 100
    near = [[i, i + 1] for i in range(n)] + [[0]]
    assert largest_matching(near) == [*range(1, n + 1), 0]


def test_two_who_want_the_same_two_tasks():
    near = [[0, 1], [0, 1], [0, 1]]
    partner = largest_matching(near)
    assert pairs(near, partner) == 2
    assert smallest_cover(near, partner) == (set(), {0, 1})


def test_a_person_can_be_the_reason():
    # Only person 0 can do the tasks 1 to 3, and all others only task 0.
    near = [[0, 1, 2, 3], [0], [0]]
    partner = largest_matching(near)
    assert pairs(near, partner) == 2
    people, tasks = smallest_cover(near, partner)
    assert people == {0} and tasks == {0}


def test_small_cases_agree_with_trying_everything():
    rng = random.Random(0)
    for _ in range(80):
        near = some_case(rng, rng.randint(1, 5), rng.randint(1, 5), 0.4)
        most = max(sum(j is not None for j in m) for m in every_matching(near))
        assert pairs(near, largest_matching(near)) == most


def test_every_largest_matching_has_its_cover():
    rng = random.Random(1)
    for _ in range(40):
        near = some_case(rng, 4, 4, 0.45)
        found = list(every_matching(near))
        most = max(sum(j is not None for j in m) for m in found)
        for partner in found:
            if sum(j is not None for j in partner) == most:
                people, tasks = smallest_cover(near, partner)
                assert len(people) + len(tasks) == most
                assert covers(near, people, tasks)


def test_three_hundred_people_with_a_proof():
    rng = random.Random(2)
    for tasks in (150, 300, 450):
        near = [
            sorted(rng.sample(range(tasks), rng.randint(0, 4))) for _ in range(300)
        ]
        partner = largest_matching(near)
        people, chosen = smallest_cover(near, partner)
        assert covers(near, people, chosen)
        assert len(people) + len(chosen) == pairs(near, partner)


def test_the_lists_stay_as_they_were():
    near = [[0, 1], [0], [1, 2], [2]]
    before = copy.deepcopy(near)
    partner = largest_matching(near)
    kept = list(partner)
    smallest_cover(near, partner)
    assert near == before and partner == kept
