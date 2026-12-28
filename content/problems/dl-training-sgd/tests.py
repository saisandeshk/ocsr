import numpy as np

from _load import load_solution

_module = load_solution(__file__)
sgd_step, descend = _module.sgd_step, _module.descend


def test_a_step_goes_against_the_gradient():
    (new,) = sgd_step([np.array([1.0, 2.0])], [np.array([10.0, -10.0])], 0.1)
    assert np.allclose(new, [0, 3])


def test_every_array_goes_against_its_own_gradient():
    params = [np.array([[1.0, 2.0], [3.0, 4.0]]), np.array([5.0]), np.array(6.0)]
    grads = [np.array([[1.0, 0.0], [0.0, 1.0]]), np.array([2.0]), np.array(-1.0)]
    weight, bias, scale = sgd_step(params, grads, 0.5)
    assert np.allclose(weight, [[0.5, 2], [3, 3.5]])
    assert np.allclose(bias, [4])
    assert np.allclose(scale, 6.5)


def test_the_weights_that_were_passed_in_stay():
    param, grad = np.array([1.0, 2.0]), np.array([1.0, 1.0])
    sgd_step([param], [grad], 0.1)
    assert np.array_equal(param, [1.0, 2.0])
    assert np.array_equal(grad, [1.0, 1.0])


def test_the_way_begins_at_the_start_and_has_every_step():
    path = descend(lambda w: np.ones_like(w), np.array([5.0, 0.0]), 0.5, 3)
    assert path.shape == (4, 2)
    assert np.allclose(path, [[5, 0], [4.5, -0.5], [4, -1], [3.5, -1.5]])


def test_no_steps_leave_the_start_alone():
    assert np.array_equal(
        descend(lambda w: w, np.array([[1.0, 2.0]]), 0.1, 0), [[[1.0, 2.0]]]
    )


def test_the_gradient_is_asked_for_at_each_new_point():
    asked = []

    def grad(w):
        asked.append(w.copy())
        return 2 * w

    path = descend(grad, np.array([8.0]), 0.25, 3)
    assert np.allclose(path[:, 0], [8, 4, 2, 1])
    assert np.allclose(np.concatenate(asked), [8, 4, 2])


def test_twice_the_inverse_of_the_curvature_is_the_limit():
    # f = 5 w^2 has the curvature 10, so the limit is 0.2 and the best rate 0.1.
    way = lambda lr: np.abs(descend(lambda w: 10 * w, np.array([1.0]), lr, 50)[:, 0])
    assert way(0.1)[1] < 1e-12
    assert way(0.19)[-1] < 0.01
    assert np.allclose(way(0.2), 1)
    assert way(0.21)[-1] > 100


def test_the_start_stays_as_it_was():
    start = np.array([1.0, -1.0])
    descend(lambda w: w, start, 0.1, 5)
    assert np.array_equal(start, [1.0, -1.0])
