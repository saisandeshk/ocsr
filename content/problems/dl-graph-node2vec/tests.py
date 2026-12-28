import numpy as np

from _load import load_solution

mod = load_solution(__file__)
step_probabilities, walk = mod.step_probabilities, mod.walk


def graph(N, edges):
    A = np.zeros((N, N))
    for i, j, *w in edges:
        A[i, j] = A[j, i] = w[0] if w else 1
    return A


def circle_of_groups(groups):
    """Groups of five in which everybody knows everybody,
    with one edge from each group to the next."""
    N = 5 * groups
    A = graph(N, [(i, j) for i in range(N) for j in range(i) if i // 5 == j // 5])
    return A + graph(N, [(5 * g + 4, (5 * g + 5) % N) for g in range(groups)])


def test_the_three_cases_by_hand():
    A = graph(5, [(0, 1), (0, 2), (1, 2), (1, 3), (1, 4)])
    # Weights: back 1/0.5 = 2, node 2 has 1, nodes 3 and 4 have 1/4 each.
    # The sum is 3.5.
    assert np.allclose(
        step_probabilities(A, 0, 1, 0.5, 4), np.array([2, 0, 1, 0.25, 0.25]) / 3.5
    )


def test_with_both_at_one_it_is_a_plain_walk():
    A = circle_of_groups(3)
    assert np.allclose(step_probabilities(A, 0, 4, 1, 1), A[4] / A[4].sum())


def test_the_weights_of_the_edges_count():
    A = graph(4, [(0, 1, 3), (1, 2, 5), (0, 2, 7), (1, 3, 2)])
    assert np.allclose(step_probabilities(A, 0, 1, 1, 1), np.array([3, 0, 5, 2]) / 10)
    assert np.allclose(step_probabilities(A, 0, 1, 3, 0.5), np.array([1, 0, 5, 4]) / 10)


def test_only_neighbors_can_be_next():
    rng = np.random.default_rng(0)
    A = np.triu(rng.random((9, 9)), 1) * (np.triu(rng.random((9, 9)), 1) > 0.4)
    A = A + A.T
    for before, now in np.argwhere(A > 0):
        got = step_probabilities(A, before, now, 0.3, 2.5)
        assert np.isclose(got.sum(), 1) and np.array_equal(got > 0, A[now] > 0)


def test_a_walk_goes_along_edges_from_its_start():
    A, rng = circle_of_groups(4), np.random.default_rng(1)
    path = walk(A, 7, 50, 2, 0.5, rng)
    assert path.shape == (50,) and path.dtype.kind == "i" and path[0] == 7
    assert np.all(A[path[:-1], path[1:]] > 0)
    assert np.array_equal(walk(A, 7, 1, 2, 0.5, rng), [7])


def test_the_first_step_knows_no_factors():
    A, rng = graph(3, [(0, 1, 1), (0, 2, 3)]), np.random.default_rng(2)
    first = [walk(A, 0, 2, 50, 0.02, rng)[1] for _ in range(4000)]
    assert abs(np.mean(np.array(first) == 2) - 0.75) < 0.03


def test_the_second_step_follows_the_probabilities():
    A, rng = (
        graph(5, [(0, 1), (0, 2), (1, 2), (1, 3), (1, 4)]),
        np.random.default_rng(3),
    )
    walks = np.array([walk(A, 0, 3, 0.5, 4, rng) for _ in range(5000)])
    after_one = walks[walks[:, 1] == 1, 2]
    got = np.bincount(after_one, minlength=5) / len(after_one)
    assert np.allclose(got, step_probabilities(A, 0, 1, 0.5, 4), atol=0.04)


def test_a_small_q_leads_far_away():
    A, rng = circle_of_groups(8), np.random.default_rng(4)
    groups = lambda p, q: np.mean(
        [len(set(walk(A, 0, 30, p, q, rng) // 5)) for _ in range(60)]
    )
    assert groups(1, 20) < 1.7 < 2 < groups(1, 1) < 3.2 < 4 < groups(1, 0.05)
