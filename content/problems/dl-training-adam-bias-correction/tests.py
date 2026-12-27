import numpy as np

from _load import load_solution

_module = load_solution(__file__)
update_moments, bias_correct = _module.update_moments, _module.bias_correct


def test_one_gradient_from_zero():
    m, v = update_moments(0.0, 0.0, 4.0)
    assert np.isclose(m, 0.4)
    assert np.isclose(v, 0.016)


def test_the_old_averages_keep_their_share():
    m, v = update_moments(10.0, 100.0, 2.0, beta1=0.5, beta2=0.75)
    assert np.isclose(m, 6.0)
    assert np.isclose(v, 76.0)


def test_the_second_one_is_an_average_of_squares():
    m, v = 0.0, 0.0
    for grad in (3.0, -3.0) * 200:
        m, v = update_moments(m, v, grad, beta2=0.9)
    assert abs(m) < 0.2  # up and down cancel
    assert np.isclose(v, 9.0)  # their size does not


def test_the_correction_gives_a_constant_gradient_back():
    m, v = 0.0, 0.0
    for t in range(1, 30):
        m, v = update_moments(m, v, -5.0)
        assert np.isclose(bias_correct(m, 0.9, t), -5.0)
        assert np.isclose(bias_correct(v, 0.999, t), 25.0)


def test_corrected_the_factors_of_the_gradients_add_up_to_1():
    # With beta = 0.5, three gradients count 1/8, 2/8 and 4/8, together 7/8.
    m = 0.0
    for grad in (8.0, 16.0, 32.0):
        m, _ = update_moments(m, 0.0, grad, beta1=0.5)
    assert np.isclose(m, 1 + 4 + 16)
    assert np.isclose(bias_correct(m, 0.5, 3), 24.0)


def test_after_many_steps_there_is_nothing_to_correct():
    assert np.isclose(bias_correct(2.0, 0.9, 500), 2.0)


def test_arrays_go_through_element_by_element():
    m, v, grad = np.array([1.0, 0.0]), np.array([0.0, 4.0]), np.array([10.0, -20.0])
    new_m, new_v = update_moments(m, v, grad)
    assert np.allclose(new_m, [1.9, -2.0])
    assert np.allclose(new_v, [0.1, 4.396])
    assert np.allclose(bias_correct(new_m, 0.9, 1), [19, -20])
    assert np.array_equal(m, [1.0, 0.0])
    assert np.array_equal(v, [0.0, 4.0])
