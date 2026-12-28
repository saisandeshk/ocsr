import numpy as np

from _load import load_solution

jacobian = load_solution(__file__).jacobian


def test_a_linear_map_gives_its_matrix():
    A = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
    got = jacobian(lambda x: A @ x, np.array([0.1, 0.2, 0.3]))
    assert got.shape == (2, 3) and np.allclose(got, A, rtol=1e-7)


def test_a_curved_map_by_hand():
    f = lambda x: np.array([x[0] ** 2 * x[1], np.sin(x[1]), x[0]])
    got = jacobian(f, np.array([3.0, 0.5]))
    assert np.allclose(got, [[3, 9], [0, np.cos(0.5)], [1, 0]], atol=1e-7)


def test_inputs_of_very_different_size():
    f = lambda x: np.array([x[0] * x[1], x[0] / x[1]])
    got = jacobian(f, np.array([-3e12, 0.5]))
    assert np.allclose(got, [[0.5, -3e12], [2, 1.2e13]], rtol=1e-7)


def test_inputs_at_zero():
    got = jacobian(lambda x: np.array([np.exp(x[0]) + 5 * x[1]]), np.zeros(2))
    assert np.allclose(got, [[1, 5]], rtol=1e-7)


def test_the_steps_are_as_described():
    x, seen = np.array([10.0, -20.0, 0.25]), []

    def f(z):
        seen.append(z)
        return np.array([z.sum()])

    jacobian(f, x, step=0.01)
    assert len(seen) == 6
    moves = np.array([z - x for z in seen])
    assert (np.count_nonzero(moves, axis=1) == 1).all()
    assert np.allclose(moves.max(axis=0), [0.1, 0.2, 0.01]) and np.allclose(
        moves.min(axis=0), [-0.1, -0.2, -0.01]
    )


def test_a_step_to_both_sides():
    # For x^3 the result is 3x^2 + h^2. To one side only, it would be 3x^2 + 3xh + h^2.
    assert np.allclose(jacobian(lambda x: x**3, np.array([1.0]), step=0.1), [[3.01]])


def test_as_many_outputs_as_inputs():
    f = lambda x: np.array([x[1], 2 * x[0]])
    assert np.allclose(jacobian(f, np.array([1.0, 1.0])), [[0, 1], [2, 0]], atol=1e-7)


def test_whole_numbers_and_an_unchanged_point():
    x = np.array([2, 3])
    got = jacobian(lambda z: np.array([z[0] ** 2 * z[1]]), x)
    assert np.allclose(got, [[12, 4]], rtol=1e-7) and x.tolist() == [2, 3]
