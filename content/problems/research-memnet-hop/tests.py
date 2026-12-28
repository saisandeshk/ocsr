import math

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
hop, run_hops = _module.hop, _module.run_hops


def test_one_look_by_hand():
    # Scores ln 3 and 0: three quarters and one quarter.
    u, p = hop(
        np.array([1.0, 0.0]),
        np.array([[math.log(3), 5.0], [0.0, 7.0]]),
        np.array([[4.0, 0.0], [0.0, 8.0]]),
    )
    assert np.allclose(p, [0.75, 0.25]) and np.allclose(u, [4, 2])


def test_more_sentences_than_numbers_in_the_state():
    rng = np.random.default_rng(0)
    u, keys, values = (
        rng.normal(size=3),
        rng.normal(size=(7, 3)),
        rng.normal(size=(7, 3)),
    )
    e = [math.exp(sum(k * x for k, x in zip(row, u))) for row in keys]
    want = [
        u[d] + sum(e[i] / sum(e) * values[i, d] for i in range(7)) for d in range(3)
    ]
    got, p = hop(u, keys, values)
    assert (
        np.allclose(got, want)
        and np.allclose(p, np.array(e) / sum(e))
        and p.shape == (7,)
    )


def test_each_hop_asks_with_the_state_of_the_last_one():
    rng = np.random.default_rng(1)
    u, memory = (
        rng.normal(size=4),
        [(rng.normal(size=(5, 4)), rng.normal(size=(5, 4))) for _ in range(3)],
    )
    want, rows = u, []
    for keys, values in memory:
        want, p = hop(want, keys, values)
        rows.append(p)
    got, looks = run_hops(u, memory)
    assert np.allclose(got, want) and looks.shape == (3, 5) and np.allclose(looks, rows)


def test_a_chain_is_followed_link_by_link():
    # Sentence i leads from word i to word i + 1, and the network starts at word 0.
    keys, values = 30 * np.eye(6)[:5], np.eye(6)[1:]
    for hops in range(1, 4):
        # Later links are louder, or the network would look at the first one again.
        memory = [(keys * (1 + np.arange(5)[:, None]), values)] * hops
        _, looks = run_hops(np.eye(6)[0], memory)
        assert looks.argmax(axis=1).tolist() == list(range(hops))


def test_the_question_is_kept():
    question = np.array([3.0, -1.0, 2.0])
    u, _ = run_hops(question, [(np.zeros((2, 3)), np.zeros((2, 3)))] * 4)
    assert np.allclose(u, question)


def test_large_scores_do_not_overflow():
    with np.errstate(over="raise", invalid="raise"):
        u, p = hop(
            np.array([1000.0]), np.array([[2.0], [1.0]]), np.array([[5.0], [7.0]])
        )
    assert np.allclose(p, [1, 0]) and np.allclose(u, 1005)


def test_no_hops_leave_the_state_alone():
    u, looks = run_hops(np.array([1.0, 2.0]), [])
    assert u.tolist() == [1, 2] and looks.shape == (0, 0)


def test_what_is_passed_in_stays():
    u, keys, values = np.ones(2), np.ones((3, 2)), np.ones((3, 2))
    run_hops(u, [(keys, values)] * 2)
    assert (u == 1).all() and (keys == 1).all() and (values == 1).all()
