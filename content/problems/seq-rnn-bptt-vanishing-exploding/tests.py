import numpy as np
from solution import clipped, memory, reach

rng = np.random.default_rng(0)


def test_without_a_step_back_there_is_only_the_start():
    np.testing.assert_allclose(
        reach(np.eye(2), np.ones((1, 2)), np.array([3.0, 4.0])), [5]
    )


def test_a_step_uses_the_slope_of_the_later_state():
    states = np.array([[0.9], [0.5], [0.0]])
    # From the last to the second: slope 1. From there to the first: slope 0.75.
    # The first row is never used.
    np.testing.assert_allclose(
        reach(np.array([[2.0]]), states, np.array([1.0])), [1, 2, 3]
    )


def test_the_lengths_agree_with_the_real_gradient():
    n, T = 3, 6
    W, inputs, g = rng.normal(size=(n, n)), rng.normal(size=(T, n)), rng.normal(size=n)

    def run(start, first):
        """The states from step `first` on, if the state before it is `start`."""
        states, h = [], start
        for x in inputs[first:]:
            h = np.tanh(W @ h + x)
            states.append(h)
        return states

    states = np.array(run(np.zeros(n), 0))
    want = [np.linalg.norm(g)]
    for t in range(T - 2, -1, -1):
        steps = 1e-6 * np.eye(n)
        slopes = [
            (g @ run(states[t] + s, t + 1)[-1] - g @ run(states[t] - s, t + 1)[-1])
            / 2e-6
            for s in steps
        ]
        want.append(np.linalg.norm(slopes))
    np.testing.assert_allclose(reach(W, states, g), want, atol=1e-7)


def test_a_turn_without_a_slope_keeps_the_length():
    turn = np.linalg.qr(rng.normal(size=(5, 5)))[0]
    np.testing.assert_allclose(reach(turn, np.zeros((30, 5)), np.ones(5)), np.sqrt(5))


def test_memory_ends_where_too_little_is_left():
    lengths = np.array([2.0, 1.0, 0.5, 0.019, 0.5])
    assert memory(lengths) == 3
    assert memory(lengths, share=0.3) == 2
    assert memory(lengths, share=0.001) is None
    assert memory(np.zeros(4)) is None


def test_exactly_the_share_is_not_less():
    assert memory(np.array([1.0, 0.5, 0.25]), share=0.5) == 2


def test_clipping_shortens_and_keeps_the_direction():
    np.testing.assert_allclose(clipped(np.array([3.0, 4.0]), 1.0), [0.6, 0.8])
    np.testing.assert_allclose(clipped(np.array([3.0, 4.0]), 5.0), [3, 4])
    np.testing.assert_allclose(clipped(np.array([0.3, 0.4]), 5.0), [0.3, 0.4])
    np.testing.assert_allclose(clipped(np.zeros(3), 1.0), 0)


def test_nothing_that_is_passed_in_changes():
    W, states, grad = (
        rng.normal(size=(2, 2)),
        rng.normal(size=(4, 2)),
        np.array([10.0, 0.0]),
    )
    before = W.copy(), states.copy()
    reach(W, states, grad)
    clipped(grad, 1.0)
    np.testing.assert_array_equal(W, before[0])
    np.testing.assert_array_equal(states, before[1])
    assert grad.tolist() == [10, 0]
