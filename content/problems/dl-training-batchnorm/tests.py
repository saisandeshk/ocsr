import numpy as np

from _load import load_solution

batchnorm_forward = load_solution(__file__).batchnorm_forward


def some(N=16, D=3, seed=0):
    rng = np.random.default_rng(seed)
    return rng.normal(size=(N, D)) * [1, 10, 0.1] + [5, -20, 0]


ONE, ZERO = np.ones(3), np.zeros(3)


def test_a_batch_lies_around_0():
    y, _, _ = batchnorm_forward(some(), ONE, ZERO, ZERO, ONE, eps=0)
    assert np.allclose(y.mean(axis=0), 0) and np.allclose(y.std(axis=0), 1)


def test_gamma_and_beta_come_last():
    gamma, beta = np.array([2.0, 3.0, 4.0]), np.array([-1.0, 0.0, 7.0])
    y, _, _ = batchnorm_forward(some(), gamma, beta, ZERO, ONE, eps=0)
    assert np.allclose(y.mean(axis=0), beta) and np.allclose(y.std(axis=0), gamma)


def test_the_running_numbers_move_by_a_tenth():
    x = np.array([[1.0], [3.0]])
    _, mean, var = batchnorm_forward(
        x, np.ones(1), np.zeros(1), np.array([10.0]), np.array([5.0])
    )
    # The batch has the mean 2, and its variance is 2 if one divides by N - 1.
    assert np.allclose(mean, [9.2]) and np.allclose(var, [4.7])


def test_another_momentum_is_used():
    x = np.array([[1.0], [3.0]])
    _, mean, var = batchnorm_forward(
        x, np.ones(1), np.zeros(1), np.array([10.0]), np.array([5.0]), momentum=1.0
    )
    assert np.allclose(mean, [2]) and np.allclose(var, [2])


def test_in_use_the_running_numbers_count():
    x, mean, var = some(), np.array([5.0, -20.0, 0.0]), np.array([4.0, 100.0, 1.0])
    y, new_mean, new_var = batchnorm_forward(
        x, ONE, ZERO, mean, var, eps=0, training=False
    )
    assert np.allclose(y, (x - mean) / [2, 10, 1])
    assert np.array_equal(new_mean, mean) and np.array_equal(new_var, var)


def test_in_use_an_example_does_not_depend_on_its_neighbors():
    x = some()
    together, _, _ = batchnorm_forward(x, ONE, ZERO, ZERO, ONE, training=False)
    alone, _, _ = batchnorm_forward(x[:1], ONE, ZERO, ZERO, ONE, training=False)
    assert np.allclose(together[:1], alone)


def test_a_feature_without_variance():
    with np.errstate(all="raise"):
        y, _, _ = batchnorm_forward(np.full((4, 3), 7.0), ONE, ZERO, ZERO, ONE)
    assert np.allclose(y, 0)


def test_it_agrees_with_pytorch():
    # torch.nn.BatchNorm1d(2) on this batch, with its weights at 2 and 0.5,
    # and what it has stored afterwards.
    x = np.array([[1.0, -2.0], [2.0, 0.0], [4.0, 5.0]])
    y, mean, var = batchnorm_forward(
        x, np.full(2, 2.0), np.full(2, 0.5), np.zeros(2), np.ones(2)
    )
    assert np.allclose(
        y,
        [
            [-1.63808306, -1.53809749],
            [-0.03452077, -0.17936583],
            [3.17260383, 3.21746331],
        ],
    )
    assert np.allclose(mean, [0.23333333, 0.1]) and np.allclose(var, [1.13333333, 2.2])


def test_nothing_that_was_passed_in_is_changed():
    x, mean, var = some(), ZERO.copy(), ONE.copy()
    before = x.copy()
    batchnorm_forward(x, ONE, ZERO, mean, var)
    assert np.array_equal(x, before) and (mean == 0).all() and (var == 1).all()
