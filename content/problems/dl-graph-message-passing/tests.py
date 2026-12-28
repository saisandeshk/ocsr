import warnings

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
message_passing = mod.message_passing

sender = lambda s, r: s


def slowly(x, edges, message, gather):
    """One node after the other."""
    rows = []
    for i in range(len(x)):
        got = [message(x[[s]], x[[r]])[0] for s, r in edges if r == i]
        width = message(x[:1], x[:1]).shape[1]
        rows.append(
            {"sum": np.sum, "mean": np.mean, "max": np.max}[gather](got, axis=0)
            if got
            else np.zeros(width)
        )
    return np.array(rows)


def test_all_messages_of_a_node_are_added():
    x = np.array([[1.0], [10.0], [100.0]])
    edges = np.array([[0, 2], [1, 2], [2, 0]])
    assert np.allclose(message_passing(x, edges, sender, "sum"), [[100], [0], [11]])


def test_an_edge_works_in_one_direction():
    x = np.array([[1.0], [10.0]])
    assert np.allclose(
        message_passing(x, np.array([[0, 1]]), sender, "sum"), [[0], [1]]
    )


def test_the_same_edge_twice_counts_twice():
    x = np.array([[1.0], [10.0], [4.0]])
    edges = np.array([[0, 2], [1, 2], [0, 2]])
    assert np.allclose(message_passing(x, edges, sender, "sum")[2], 12)
    assert np.allclose(message_passing(x, edges, sender, "mean")[2], 4)


def test_the_largest_of_negative_messages_is_negative():
    x = np.array([[-3.0, -1.0], [-2.0, -5.0], [0.0, 0.0]])
    assert np.allclose(
        message_passing(x, np.array([[0, 2], [1, 2]]), sender, "max")[2], [-2, -1]
    )


def test_a_node_without_messages_gets_zeros():
    x, edges = np.full((3, 2), 7.0), np.array([[0, 1]])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        for gather in ("sum", "mean", "max"):
            assert np.array_equal(
                message_passing(x, edges, sender, gather), [[0, 0], [7, 7], [0, 0]]
            )


def test_a_message_can_use_both_ends_and_have_another_width():
    x = np.array([[1.0, 2.0], [4.0, 8.0], [0.0, 1.0]])
    both = lambda s, r: np.concatenate([s - r, s * r, s[:, :1]], axis=1)
    got = message_passing(x, np.array([[0, 1], [2, 1]]), both, "sum")
    assert got.shape == (3, 5) and np.allclose(
        got[1], [-3 - 4, -6 - 7, 4 + 0, 16 + 8, 1 + 0]
    )


def test_it_agrees_with_one_node_after_the_other():
    rng = np.random.default_rng(0)
    x, edges, W = (
        rng.normal(size=(20, 3)),
        rng.integers(0, 20, size=(60, 2)),
        rng.normal(size=(3, 4)),
    )
    for gather in ("sum", "mean", "max"):
        message = lambda s, r: np.tanh((s - 2 * r) @ W)
        assert np.allclose(
            message_passing(x, edges, message, gather),
            slowly(x, edges, message, gather),
        )


def test_other_numbers_for_the_nodes_move_the_rows_along():
    rng = np.random.default_rng(1)
    x, edges, new = (
        rng.normal(size=(9, 2)),
        rng.integers(0, 9, size=(25, 2)),
        rng.permutation(9),
    )
    moved = np.zeros_like(x)
    moved[new] = x
    for gather in ("sum", "mean", "max"):
        a = message_passing(x, edges, sender, gather)
        assert np.allclose(message_passing(moved, new[edges], sender, gather)[new], a)


def test_all_edges_go_through_the_function_in_one_call():
    calls, x = [], np.ones((4, 2))
    message_passing(
        x,
        np.array([[0, 1], [1, 2], [2, 3]]),
        lambda s, r: calls.append(s.shape) or s,
        "mean",
    )
    assert calls == [(3, 2)] and np.array_equal(x, np.ones((4, 2)))
