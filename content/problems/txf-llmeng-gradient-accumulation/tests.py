import numpy as np

from _load import load_solution

train = load_solution(__file__).train
FREE = 1e9


def cut(grads, sizes):
    ends = np.cumsum(sizes)
    assert ends[-1] == len(grads)
    return [(grads[e - s : e].sum(axis=0), int(s)) for e, s in zip(ends, sizes)]


def test_one_bite_is_one_step():
    w, steps = train(np.array([1.0, 1.0]), [(np.array([4.0, 8.0]), 4)], 1, 0.5, FREE)
    assert np.allclose(w, [0.5, 0]) and steps == 1


def test_the_mean_is_taken_over_the_tokens():
    # 10 + 3 by 1 + 3 tokens is 3.25. The mean of the means would be 5.5.
    w, _ = train(
        np.zeros(1), [(np.array([10.0]), 1), (np.array([3.0]), 3)], 2, 1.0, FREE
    )
    assert np.allclose(w, [-3.25])


def test_the_bites_do_not_change_the_step():
    grads = np.random.default_rng(0).normal(size=(60, 4))
    want = train(np.ones(4), cut(grads, [60]), 1, 0.3, 0.1)[0]
    for sizes in ([20, 20, 20], [1, 58, 1], [0, 30, 30], [7] * 8 + [4]):
        got, steps = train(np.ones(4), cut(grads, sizes), len(sizes), 0.3, 0.1)
        assert steps == 1 and np.allclose(got, want)


def test_the_limit_is_for_the_whole_step():
    # Two bites that point in opposite directions: together they are short,
    # so nothing is clipped.
    bites = [(np.array([100.0, 1.0]), 1), (np.array([-100.0, 1.0]), 1)]
    assert np.allclose(train(np.zeros(2), bites, 2, 1.0, 5.0)[0], [0, -1])


def test_a_long_gradient_is_cut_to_the_limit():
    w, _ = train(np.zeros(2), [(np.array([30.0, 40.0]), 1)], 1, 1.0, 4.0)
    assert np.allclose(w, [-2.4, -3.2])


def test_the_rest_makes_a_last_step():
    one = (np.array([2.0]), 2)
    w, steps = train(np.zeros(1), [one] * 7, 3, 1.0, FREE)
    assert steps == 3 and np.allclose(w, [-3])
    assert train(np.zeros(1), [one] * 6, 3, 1.0, FREE)[1] == 2


def test_no_bites_change_nothing():
    w = np.array([3.0])
    got, steps = train(w, [], 4, 1.0, 1.0)
    got[0] = 9
    assert steps == 0 and w[0] == 3


def test_nothing_that_was_passed_in_is_changed():
    w, g = np.ones(2), np.array([50.0, 0.0])
    train(w, [(g, 2), (g, 3)], 2, 1.0, 0.5)
    assert w.tolist() == [1, 1] and g.tolist() == [50, 0]
