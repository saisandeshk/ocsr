import numpy as np

from _load import load_solution

mod = load_solution(__file__)
momentum_update, enqueue, moco_loss = mod.momentum_update, mod.enqueue, mod.moco_loss


def unit_rows(n, D, seed):
    x = np.random.default_rng(seed).normal(size=(n, D))
    return x / np.linalg.norm(x, axis=1, keepdims=True)


def test_the_slow_network_goes_a_small_way():
    slow, fast = (
        [np.array([1.0, 2.0]), np.array([[10.0]])],
        [np.array([2.0, 0.0]), np.array([[0.0]])],
    )
    got = momentum_update(slow, fast, 0.9)
    assert (
        np.allclose(got[0], [1.1, 1.8]) and np.allclose(got[1], [[9]]) and len(got) == 2
    )
    assert np.array_equal(slow[0], [1, 2]) and np.array_equal(slow[1], [[10]])


def test_many_small_steps_are_an_average_of_the_past():
    rng, m = np.random.default_rng(0), 0.8
    history, slow = [rng.normal(size=3) for _ in range(12)], [np.zeros(3)]
    for fast in history:
        slow = momentum_update(slow, [fast], m)
    assert np.allclose(
        slow[0], sum((1 - m) * m ** (11 - t) * f for t, f in enumerate(history))
    )


def test_new_vectors_go_to_their_place():
    queue, keys = np.zeros((5, 2)), np.array([[1.0, 1.0], [2.0, 2.0]])
    new, place = enqueue(queue, 1, keys)
    assert (
        np.array_equal(new[:, 0], [0, 1, 2, 0, 0]) and place == 3 and np.all(queue == 0)
    )


def test_the_queue_goes_on_at_the_start():
    new, place = enqueue(np.arange(5.0)[:, None], 4, np.array([[10.0], [11.0], [12.0]]))
    assert np.array_equal(new[:, 0], [11, 12, 2, 3, 10]) and place == 2
    new, place = enqueue(new, 0, np.arange(20.0, 25.0)[:, None])
    assert np.array_equal(new[:, 0], [20, 21, 22, 23, 24]) and place == 0


def test_the_oldest_vectors_leave_first():
    queue, place = np.full((7, 1), -1.0), 0
    for t in range(10):
        queue, place = enqueue(queue, place, np.arange(3.0 * t, 3 * t + 3)[:, None])
    assert sorted(queue[:, 0]) == list(range(23, 30)) and queue[place, 0] == 23


def test_the_loss_of_blind_guessing_is_the_number_of_answers():
    q, k = np.tile([1.0, 0.0], (3, 1)), np.tile([0.0, 1.0], (3, 1))
    assert np.isclose(moco_loss(q, k, np.tile([0.0, -1.0], (9, 1)), 0.1), np.log(10))


def test_the_loss_agrees_with_one_row_after_the_other():
    q, k, queue = unit_rows(4, 6, 1), unit_rows(4, 6, 2), unit_rows(11, 6, 3)
    slow = []
    for i in range(4):
        e = np.exp(np.array([q[i] @ k[i], *(queue @ q[i])]) / 0.3)
        slow.append(-np.log(e[0] / e.sum()))
    got = moco_loss(q, k, queue, 0.3)
    assert isinstance(got, float) and np.isclose(got, np.mean(slow))


def test_large_scores_do_no_harm():
    q = np.array([[1.0, 0.0]])
    with np.errstate(over="raise", invalid="raise"):
        assert (
            np.isclose(moco_loss(q, -q, q, 0.002), 1000)
            and moco_loss(q, q, -q, 0.002) == 0
        )
