import numpy as np

from _load import load_solution

mod = load_solution(__file__)
hard_vote, soft_vote, product_vote = mod.hard_vote, mod.soft_vote, mod.product_vote
SHAPES = ((3, 5, 2), (4, 6, 3), (5, 1, 4))


def random_p(shape, seed=0):
    P = np.random.default_rng(seed).random(shape) ** 3
    return P / P.sum(axis=2, keepdims=True)


def test_two_who_guess_against_one_who_knows():
    P = np.array([[[0.55, 0.45]], [[0.55, 0.45]], [[0.05, 0.95]]])
    assert (
        hard_vote(P).tolist() == [0]
        and soft_vote(P).tolist() == [1]
        and product_vote(P).tolist() == [1]
    )


def test_a_single_model_is_followed_by_all():
    P = random_p((1, 7, 3))
    for vote in (hard_vote, soft_vote, product_vote):
        assert vote(P).tolist() == P[0].argmax(axis=1).tolist()


def test_hard_votes_are_counted_row_by_row():
    for shape in SHAPES:
        P = random_p(shape, 1)
        want = []
        for n in range(shape[1]):
            votes = [int(np.argmax(P[m, n])) for m in range(shape[0])]
            want.append(min(set(votes), key=lambda k: (-votes.count(k), k)))
        assert hard_vote(P).shape == (shape[1],) and hard_vote(P).tolist() == want


def test_soft_votes_and_products_agree_with_loops():
    for shape in SHAPES:
        P = random_p(shape, 2)
        means = [
            [sum(P[m, n, k] for m in range(shape[0])) for k in range(shape[2])]
            for n in range(shape[1])
        ]
        products = [
            [np.prod(P[:, n, k]) for k in range(shape[2])] for n in range(shape[1])
        ]
        assert soft_vote(P).tolist() == np.argmax(means, axis=1).tolist()
        assert product_vote(P).tolist() == np.argmax(products, axis=1).tolist()


def test_a_tie_goes_to_the_smallest_class():
    P = np.array([[[0.0, 1.0, 0.0]], [[0.0, 0.0, 1.0]]])
    assert (
        hard_vote(P).tolist() == [1]
        and soft_vote(P).tolist() == [1]
        and product_vote(P).tolist() == [1]
    )
    assert hard_vote(np.full((1, 2, 3), 1 / 3)).tolist() == [0, 0]


def test_a_zero_is_a_veto_but_not_forever():
    one = [[0.0, 1.0]]
    assert product_vote(np.array([[[0.9, 0.1]]] * 2 + [one])).tolist() == [1]
    # Thirteen factors of 9 are more than 10 ** 12.
    assert product_vote(np.array([[[0.9, 0.1]]] * 13 + [one])).tolist() == [0]


def test_a_thousand_models_do_not_run_into_zero():
    P = np.tile([[[0.3, 0.33, 0.37]]], (2000, 1, 1))
    assert product_vote(P).tolist() == [2]


def test_the_probabilities_stay_as_they_are():
    P = np.array([[[0.0, 1.0]], [[0.5, 0.5]]])
    for vote in (hard_vote, soft_vote, product_vote):
        vote(P)
    assert P.tolist() == [[[0, 1]], [[0.5, 0.5]]]
