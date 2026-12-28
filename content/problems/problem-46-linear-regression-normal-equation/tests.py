import numpy as np

from _load import load_solution

_module = load_solution(__file__)
fit = _module.fit
curve = _module.curve

LINE = [lambda t: 1, lambda t: t]


def test_a_constant_alone_is_the_mean():
    x, y = np.array([0.0, 5.0, 9.0]), np.array([1.0, 2.0, 6.0])
    assert np.allclose(fit([lambda t: 1], x, y), [3])


def test_a_line_through_three_points_by_hand():
    # The mean is (1, 2), and the slope (1 * 1 + 1 * 2) / 2.
    w = fit(LINE, np.array([0.0, 1.0, 2.0]), np.array([1.0, 1.0, 4.0]))
    assert np.allclose(w, [0.5, 1.5])


def test_the_weights_of_a_mixture_are_found():
    functions = [np.sin, np.exp, lambda t: t**2, lambda t: 1]
    x, w = np.linspace(-1, 2, 25), np.array([2.0, -0.5, 3.0, 1.0])
    y = 2 * np.sin(x) - 0.5 * np.exp(x) + 3 * x**2 + 1
    assert np.allclose(fit(functions, x, y), w)
    new = np.array([-3.0, 0.0, 0.5, 7.0])
    assert np.allclose(
        curve(functions, w, new), 2 * np.sin(new) - 0.5 * np.exp(new) + 3 * new**2 + 1
    )


def test_the_errors_have_nothing_to_do_with_any_function():
    rng = np.random.default_rng(0)
    x, y = rng.uniform(0, 5, size=40), rng.normal(size=40)
    functions = [lambda t: 1, np.cos, np.sqrt]
    errors = y - curve(functions, fit(functions, x, y), x)
    for f in functions:
        assert np.isclose(np.sum(errors * f(x)), 0, atol=1e-9)


def test_no_other_weights_are_better():
    rng = np.random.default_rng(1)
    x, y = rng.uniform(-1, 1, size=30), rng.normal(size=30)
    functions = [lambda t: t, lambda t: t**3]
    w = fit(functions, x, y)
    best = np.sum((curve(functions, w, x) - y) ** 2)
    for change in rng.normal(size=(50, 2)):
        assert np.sum((curve(functions, w + 0.1 * change, x) - y) ** 2) > best


def test_a_single_new_point():
    got = curve(LINE, np.array([1.0, 2.0]), np.array([10.0]))
    assert got.shape == (1,) and np.allclose(got, [21])


def test_whole_numbers_and_unchanged_inputs():
    x, y = np.array([0, 1, 2]), np.array([1, 3, 5])
    assert np.allclose(fit(LINE, x, y), [1, 2])
    assert x.tolist() == [0, 1, 2] and y.tolist() == [1, 3, 5]
