import math

from _load import load_solution

mod = load_solution(__file__)
euler, rk4, solve, order = mod.euler, mod.rk4, mod.solve, mod.order


def close(p, q, rel=1e-9):
    return all(math.isclose(a, b, rel_tol=rel, abs_tol=1e-12)
               for a, b in zip(p, q, strict=True))


def circle(t, y):
    return [-y[1], y[0]]


def wave(t, y):
    return [y[0] * math.cos(t)]


def test_one_step_of_euler_by_hand():
    assert close(euler(lambda t, y: [t + y[0]], 2, [3.0], 0.5), [5.5])
    assert close(euler(circle, 0, [1.0, 0.0], 0.1), [1, 0.1])


def test_one_step_of_runge_kutta_for_growth():
    # For y' = y the step is the beginning of the series of exp(h).
    h = 0.3
    assert close(rk4(lambda t, y: y[:], 0, [2.0], h),
                 [2 * (1 + h + h**2 / 2 + h**3 / 6 + h**4 / 24)])


def test_slopes_that_depend_on_the_time_only():
    # Then it is Simpson's rule, which is exact for cubic polynomials.
    assert close(rk4(lambda t, y: [4 * t**3], 1, [0.0], 2), [3**4 - 1])
    assert close(solve(euler, lambda t, y: [t], [0.0], 0, 1, 4), [(0 + 1 + 2 + 3) / 16])


def test_the_state_is_not_changed():
    y = [1.0, 0.0]
    euler(circle, 0, y, 0.1), rk4(circle, 0, y, 0.1), solve(rk4, circle, y, 0, 1, 5)
    assert y == [1.0, 0.0]


def test_a_circle_and_a_time_that_matters():
    assert close(solve(rk4, circle, [1.0, 0.0], 0, 2, 400), [math.cos(2), math.sin(2)])
    assert close(solve(rk4, wave, [1.0], 0, 2, 400), [math.exp(math.sin(2))])
    assert close(solve(rk4, lambda t, y: [2 * t * y[0]], [1.0], 1, 1.5, 400),
                 [math.exp(1.25)])


def test_going_back_in_time():
    there = solve(rk4, wave, [1.0], 0, 3, 300)
    assert close(solve(rk4, wave, there, 3, 0, 300), [1.0], rel=1e-7)


def test_the_measured_orders():
    for f, y, end, exact in [(wave, [1.0], 2, [math.exp(math.sin(2))]),
                             (circle, [1.0, 0.0], 1, [math.cos(1), math.sin(1)])]:
        assert abs(order(euler, f, y, 0, end, 200, exact) - 1) < 0.05
        assert abs(order(rk4, f, y, 0, end, 40, exact) - 4) < 0.1


def test_the_order_of_another_method():
    def midpoint(f, t, y, h):
        half = [a + h / 2 * b for a, b in zip(y, f(t, y))]
        return [a + h * b for a, b in zip(y, f(t + h / 2, half))]

    exact = [math.exp(math.sin(2))]
    assert abs(order(midpoint, wave, [1.0], 0, 2, 200, exact) - 2) < 0.05


def test_the_largest_error_counts_whatever_its_sign():
    def lopsided(f, t, y, h):
        return [y[0] - h * h, y[1] + h**3]

    # After n steps of 1 / n, the errors are -1 / n and 1 / n ** 2.
    got = order(lopsided, circle, [0.0, 0.0], 0, 1, 10, [0.0, 0.0])
    assert abs(got - 1) < 1e-9


def test_the_number_of_calls():
    for step, calls in ((euler, 1), (rk4, 4)):
        seen = []

        def f(t, y):
            seen.append(t)
            return [1.0]
        solve(step, f, [0.0], 0, 1, 10)
        assert len(seen) == 10 * calls
