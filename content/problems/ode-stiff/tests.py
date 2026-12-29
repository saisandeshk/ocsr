import math

from _load import load_solution

mod = load_solution(__file__)
forward, backward, largest_step = mod.forward, mod.backward, mod.largest_step


def close(x, y, rel=1e-9):
    return math.isclose(x, y, rel_tol=rel, abs_tol=1e-12)


def exact(rate, y, t):
    """The solution for g = cos: a wave that lags behind, and a part that dies out."""

    def wave(t):
        return (rate * rate * math.cos(t) + rate * math.sin(t)) / (1 + rate * rate)

    return wave(t) + (y - wave(0)) * math.exp(-rate * t)


def test_two_steps_by_hand():
    # The target is t itself, the rate 2, the step 1/2: h * rate is 1.
    assert [
        close(a, b) for a, b in zip(forward(2, lambda t: t, 8, 0.5, 2), [8, 0, 0.5])
    ]
    assert forward(2, lambda t: t, 8, 0.5, 2) == [8, 0, 0.5]
    assert backward(2, lambda t: t, 8, 0.5, 2) == [8, 4.25, 2.625]


def test_no_step_returns_the_beginning():
    assert list(forward(3, math.cos, 7.0, 0.1, 0)) == [7.0]
    assert list(backward(3, math.cos, 7.0, 0.1, 0)) == [7.0]


def test_each_value_fits_to_its_slope():
    for method, at in ((forward, 0), (backward, 1)):
        rate, h = 30, 0.04
        ys = method(rate, math.sin, 2.0, h, 50)
        assert len(ys) == 51
        for k in range(50):
            slope = -rate * (ys[k + at] - math.sin((k + at) * h))
            assert close((ys[k + 1] - ys[k]) / h, slope, rel=1e-6)


def test_short_steps_come_close_to_the_solution():
    for method in (forward, backward):
        errors = [
            abs(method(20, math.cos, 0.0, 2 / n, n)[-1] - exact(20, 0.0, 2))
            for n in (200, 400, 800)
        ]
        # The order is 1: half of the step gives half of the error.
        assert errors[0] < 1e-2
        assert all(1.9 < a / b < 2.1 for a, b in zip(errors, errors[1:]))


def test_the_limit_of_the_step():
    for rate in (1, 50, 3000):
        h = largest_step(rate)
        calm = forward(rate, lambda t: 0.0, 1.0, 0.99 * h, 1000)
        wild = forward(rate, lambda t: 0.0, 1.0, 1.01 * h, 1000)
        assert abs(calm[-1]) < 1e-3 and abs(wild[-1]) > 1e3


def test_an_explosion_with_a_smooth_target():
    ys = forward(50, math.cos, 0, 0.05, 200)
    assert abs(ys[-1]) > 1e20 and ys[-1] * ys[-2] < 0


def test_backward_is_calm_for_every_step():
    for h in (0.05, 0.5, 5, 500):
        ys = backward(1000, math.cos, 100.0, h, 100)
        assert all(abs(y) <= 100 / (1 + 1000 * h) + 1 for y in ys[1:])
        assert abs(ys[-1] - math.cos(100 * h)) < 0.05
