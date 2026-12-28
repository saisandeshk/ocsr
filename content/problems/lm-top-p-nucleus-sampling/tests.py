import numpy as np

from _load import load_solution

top_p_filter = load_solution(__file__).top_p_filter


def test_the_top_of_a_sorted_list():
    got = top_p_filter(np.array([0.5, 0.3, 0.15, 0.05]), 0.7)
    assert np.allclose(got, [0.625, 0.375, 0, 0])


def test_every_token_stays_at_its_place():
    got = top_p_filter(np.array([0.05, 0.15, 0.3, 0.5]), 0.7)
    assert np.allclose(got, [0, 0, 0.375, 0.625])


def test_the_token_that_reaches_p_is_kept():
    # 0.4 is below 0.45, so the second one is needed as well.
    got = top_p_filter(np.array([0.1, 0.4, 0.2, 0.3]), 0.45)
    assert np.allclose(got, [0, 4 / 7, 0, 3 / 7])


def test_a_sure_model_keeps_one_token():
    assert np.allclose(top_p_filter(np.array([0.02, 0.95, 0.03]), 0.9), [0, 1, 0])
    assert np.allclose(top_p_filter(np.array([0.2, 0.5, 0.3]), 0.001), [0, 1, 0])


def test_it_ends_where_p_is_reached_exactly():
    assert np.allclose(
        top_p_filter(np.array([0.25, 0.5, 0.125, 0.125]), 0.75), [1 / 3, 2 / 3, 0, 0]
    )


def test_a_sum_that_rounding_put_a_hair_below_p():
    # In floats 0.7 + 0.1 + 0.1 is 0.8999999999999999. Three tokens reach 0.9.
    got = top_p_filter(np.array([0.7, 0.1, 0.1, 0.06, 0.04]), 0.9)
    assert np.allclose(got, [7 / 9, 1 / 9, 1 / 9, 0, 0])


def test_of_equal_ones_the_first_come_first():
    got = top_p_filter(np.array([0.1, 0.25, 0.1, 0.25, 0.1, 0.1, 0.1]), 0.55)
    assert np.allclose(got, np.array([0.1, 0.25, 0, 0.25, 0, 0, 0]) / 0.6)


def test_with_p_1_nothing_is_lost():
    probs = np.array([0.1, 0.2, 0.3, 0.4])
    assert np.allclose(top_p_filter(probs, 1.0), probs)
    short = np.array([0.5, 0.3, 0.19999999])  # a sum that never gets to 1
    assert np.allclose(top_p_filter(short, 1.0), short)


def test_a_vocabulary_of_many_against_a_slow_count():
    probs = np.random.default_rng(0).dirichlet(np.full(500, 0.1))
    ranked = sorted(range(500), key=lambda i: (-probs[i], i))
    total, kept = 0.0, []
    for i in ranked:
        kept.append(i)
        total += probs[i]
        if total >= 0.8:
            break
    want = np.zeros(500)
    want[kept] = probs[kept] / total
    assert np.allclose(top_p_filter(probs, 0.8), want)


def test_the_probabilities_are_left_as_they_were():
    probs = np.array([0.2, 0.5, 0.3])
    top_p_filter(probs, 0.6)
    assert np.array_equal(probs, [0.2, 0.5, 0.3])
