import numpy as np

from _load import load_solution

mod = load_solution(__file__)
distance, margin_loss, tail_rank = mod.distance, mod.margin_loss, mod.tail_rank

# Points on a line at 0, 1, 2, 5, 5 and one step of length 1.
E = np.array([[0.0], [1.0], [2.0], [5.0], [5.0]])
R = np.array([[1.0], [-2.0]])


def test_the_distance_is_from_the_end_of_the_step():
    P, S = (
        np.array([[0.0, 0.0], [3.0, 4.0], [1.0, 1.0]]),
        np.array([[0.0, 0.0], [2.0, 3.0]]),
    )
    got = distance(P, S, np.array([[0, 0, 1], [2, 1, 1], [1, 1, 0]]))
    assert np.allclose(got, [5, 0, np.hypot(5, 7)])


def test_only_missing_distance_costs():
    good, bad = np.array([1.0, 0.0, 2.0, 0.5]), np.array([1.5, 3.0, 0.0, 1.5])
    assert np.isclose(margin_loss(good, bad, 1.0), (0.5 + 0 + 3 + 0) / 4)
    assert margin_loss(np.zeros(3), np.ones(3), 1.0) == 0


def test_the_nearest_thing_has_rank_one():
    assert tail_rank(E, R, (0, 0, 1), set()) == 1
    # From 1, the step ends at 2. The distances are 2, 1, 0, 3, 3.
    assert (
        tail_rank(E, R, (1, 0, 1), set()) == 2
        and tail_rank(E, R, (1, 0, 0), set()) == 3
    )


def test_other_right_answers_are_left_out():
    known = {(1, 0, 2), (1, 0, 0), (1, 1, 1), (0, 0, 1)}
    assert tail_rank(E, R, (1, 0, 0), known) == 2
    # The fact that is asked for is itself among the known ones, and still takes part.
    assert tail_rank(E, R, (1, 0, 2), known) == 1


def test_equal_distances_count_one_half():
    assert tail_rank(E, R, (1, 0, 3), set()) == 1 + 3 + 0.5
    # All things in one place: the right answer is in the middle, not at the top.
    assert tail_rank(np.zeros((9, 2)), np.zeros((1, 2)), (0, 0, 4), set()) == 5


def test_the_rank_agrees_with_sorting():
    rng = np.random.default_rng(0)
    P, S = rng.normal(size=(30, 4)), rng.normal(size=(3, 4))
    known = {
        tuple(int(x) for x in f)
        for f in np.stack(
            [
                rng.integers(0, 30, 400),
                rng.integers(0, 3, 400),
                rng.integers(0, 30, 400),
            ],
            1,
        )
    }
    for h, r, t in list(known)[:40]:
        order = np.argsort(distance(P, S, [(h, r, c) for c in range(30)]))
        order = [c for c in order if c == t or (h, r, c) not in known]
        assert tail_rank(P, S, (h, r, t), known) == order.index(t) + 1


def test_the_map_is_found_from_a_part_of_the_facts():
    facts = [(i, 0, i + 1) for i in range(12) if i % 4 < 3] + [
        (i, 1, i + 4) for i in range(8)
    ]
    hidden = [(5, 0, 6), (3, 1, 7), (8, 0, 9)]
    P, S = mod.train([f for f in facts if f not in hidden], 12, 2)
    assert all(tail_rank(P, S, f, set(facts)) == 1 for f in facts)


def test_a_relation_in_both_directions_costs_twice_its_step():
    rng = np.random.default_rng(1)
    P, S = rng.normal(size=(40, 3)), rng.normal(size=(1, 3))
    there = distance(P, S, [(i, 0, i + 1) for i in range(39)])
    back = distance(P, S, [(i + 1, 0, i) for i in range(39)])
    assert np.all(there + back >= 2 * np.linalg.norm(S))
    assert np.isclose(distance(P, S, [(4, 0, 4)])[0], np.linalg.norm(S))
