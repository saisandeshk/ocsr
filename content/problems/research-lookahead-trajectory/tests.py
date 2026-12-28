import numpy as np

from _load import load_solution

lookahead = load_solution(__file__).lookahead


def test_two_rounds_by_hand():
    # Three steps of +1 and a third of the way: 0, 1, 2.
    # The fast weights begin again at the slow ones.
    got = lookahead(np.array([0.0, 10.0]), lambda w: w + 1, k=3, alpha=1 / 3, rounds=2)
    assert np.allclose(got, [[1, 11], [2, 12]])


def test_the_fast_weights_start_from_the_slow_ones():
    seen = []

    def double(w):
        seen.append(float(w[0]))
        return 2 * w

    got = lookahead(np.array([1.0]), double, k=2, alpha=0.5, rounds=2)
    assert seen == [1, 2, 2.5, 5] and np.allclose(got, [[2.5], [6.25]])


def test_alpha_one_is_the_optimizer_alone():
    got = lookahead(np.array([1.0, -3.0]), lambda w: 0.5 * w, k=4, alpha=1.0, rounds=3)
    assert np.allclose(got, np.array([[1.0, -3.0]]) * 0.5 ** np.array([[4], [8], [12]]))


def test_alpha_zero_stays_at_the_start():
    got = lookahead(
        np.array([1.0, 2.0, 3.0]), lambda w: w - 7, k=2, alpha=0.0, rounds=4
    )
    assert np.allclose(got, np.tile([1.0, 2.0, 3.0], (4, 1)))


def test_no_rounds_give_an_empty_array():
    assert lookahead(np.zeros(3), lambda w: w + 1, k=5, alpha=0.5, rounds=0).shape == (
        0,
        3,
    )


def test_the_jumps_across_a_valley_cancel():
    # Each step multiplies by -1.05. A round multiplies by 0.5 + 0.5 * (-1.05)^5.
    got = lookahead(np.array([1.0]), lambda w: -1.05 * w, k=5, alpha=0.5, rounds=8)
    assert np.allclose(got[:, 0], (0.5 - 0.5 * 1.05**5) ** np.arange(1, 9))
    # With an even number of steps, nothing cancels.
    assert (
        abs(
            lookahead(np.array([1.0]), lambda w: -1.05 * w, k=4, alpha=0.5, rounds=8)[
                -1, 0
            ]
        )
        > 1
    )


def test_the_noise_that_is_left_agrees_with_the_paper():
    # 4,000 separate runs on the loss w^2 / 2 with noise in the gradient
    # and the learning rate 0.5.
    rng = np.random.default_rng(0)
    got = lookahead(
        np.zeros(4000),
        lambda w: w - 0.5 * (w + rng.normal(size=4000)),
        k=5,
        alpha=0.5,
        rounds=30,
    )
    alone = 0.5**2 / (1 - 0.5**2)
    calm, jumps = 0.25 * (1 - 0.5**10), 0.5 * (1 - 0.5**5)
    assert np.isclose(got[-1].var() / alone, calm / (calm + jumps), rtol=0.08)


def test_the_start_stays_as_it_is():
    w = np.array([1.0, 2.0])

    def in_place(x):
        x -= 0.1
        return x

    got = lookahead(w, in_place, k=2, alpha=0.5, rounds=2)
    assert np.array_equal(w, [1, 2]) and np.allclose(got, [[0.9, 1.9], [0.8, 1.8]])
