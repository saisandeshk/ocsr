import ast
import inspect

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
skipgram_pairs, sgns_loss = _module.skipgram_pairs, _module.sgns_loss


def _case(V=8, d=3, B=5, K=4, seed=1):
    rng = np.random.default_rng(seed)
    tokens = (
        rng.integers(0, V, size=B),
        rng.integers(0, V, size=B),
        rng.integers(0, V, size=(B, K)),
    )
    return rng.normal(size=(V, d)), rng.normal(size=(V, d)), *tokens


def test_the_neighbors_of_three_words():
    assert skipgram_pairs([10, 20, 30], 1) == [(10, 20), (20, 10), (20, 30), (30, 20)]


def test_a_window_of_two_from_left_to_right():
    want = [
        (1, 2),
        (1, 3),
        (2, 1),
        (2, 3),
        (2, 4),
        (3, 1),
        (3, 2),
        (3, 4),
        (4, 2),
        (4, 3),
    ]
    assert skipgram_pairs([1, 2, 3, 4], 2) == want


def test_a_word_can_be_its_own_neighbor():
    # The place itself is left out, not the word: "very very good".
    assert skipgram_pairs([5, 5, 6], 1) == [(5, 5), (5, 5), (5, 6), (6, 5)]


def test_short_texts_and_wide_windows():
    assert skipgram_pairs([], 2) == []
    assert skipgram_pairs([5], 2) == []
    assert skipgram_pairs([1, 2], 10) == [(1, 2), (2, 1)]


def test_one_pair_by_hand():
    # The center is [1, 0]. The real neighbor scores 2, the random words 0 and -1.
    W_in = np.array([[1.0, 0.0], [9.0, 9.0], [9.0, 9.0]])
    W_out = np.array([[0.0, 4.0], [2.0, 7.0], [-1.0, 3.0]])
    got = sgns_loss(W_in, W_out, np.array([0]), np.array([1]), np.array([[0, 2]]))
    assert np.isclose(got, np.log(1 + np.exp(-2)) + np.log(2) + np.log(1 + np.exp(-1)))
    assert isinstance(got, float)


def test_vectors_of_zeros_only_guess():
    W = np.zeros((6, 3))
    got = sgns_loss(
        W, W, np.array([0, 1]), np.array([2, 3]), np.array([[4, 5, 4], [1, 2, 3]])
    )
    assert np.isclose(got, 4 * np.log(2))


def test_a_batch_is_the_mean_of_its_pairs():
    W_in, W_out, center, context, negatives = _case()
    single = []
    for c, o, negs in zip(center, context, negatives):
        sigmoid = lambda x: 1 / (1 + np.exp(-x))
        single.append(
            -np.log(sigmoid(W_out[o] @ W_in[c]))
            - sum(np.log(sigmoid(-W_out[k] @ W_in[c])) for k in negs)
        )
    assert np.isclose(
        sgns_loss(W_in, W_out, center, context, negatives), np.mean(single)
    )


def test_large_scores_cost_what_they_are():
    # The scores are 1000 for the real neighbor and -1000 for the random word,
    # and then the other way round.
    W_in, W_out = np.array([[1000.0], [0.0]]), np.array([[1.0], [-1.0]])
    pair = np.array([0]), np.array([0]), np.array([[1]])
    with np.errstate(over="raise", divide="raise", invalid="raise"):
        assert np.isclose(sgns_loss(W_in, W_out, *pair), 0)
        assert np.isclose(sgns_loss(-W_in, W_out, *pair), 2000)


def test_the_loss_has_no_loop():
    tree = ast.parse(inspect.getsource(sgns_loss))
    loops = (ast.For, ast.While, ast.ListComp, ast.GeneratorExp)
    assert not any(isinstance(n, loops) for n in ast.walk(tree)), (
        "score all pairs at once"
    )


def test_the_arrays_stay_as_they_were():
    case = _case()
    before = [a.copy() for a in case]
    sgns_loss(*case)
    assert all(np.array_equal(a, b) for a, b in zip(case, before))
