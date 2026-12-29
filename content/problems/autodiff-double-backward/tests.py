import math

import pytest

from _load import load_solution

mod = load_solution(__file__)
Var, exp, log, sin, cos = mod.Var, mod.exp, mod.log, mod.sin, mod.cos
pull_back, grad, hessian_times, newton = (
    mod.pull_back, mod.grad, mod.hessian_times, mod.newton
)  # fmt: skip


def derivatives(f, x, n):
    """The first n derivatives of f at x."""
    x = Var(x)
    y, found = f(x), []
    for _ in range(n):
        y = grad(y, [x])[0]
        found.append(y.value)
    return found


def made(work):
    """How many nodes a piece of work makes."""
    count, real = [0], Var.__init__

    def counting(self, *args, **kwargs):
        count[0] += 1
        real(self, *args, **kwargs)

    Var.__init__ = counting
    try:
        work()
    finally:
        Var.__init__ = real
    return count[0]


def test_each_operation_hands_back_its_part():
    x, y, g = Var(0.7), Var(-3.0), Var(2.0)
    for node, right in (
        (x + y, [2.0, 2.0]),
        (x * y, [-6.0, 1.4]),
        (x**3, [2 * 3 * 0.49]),
        (y**-1, [-2 / 9]),
        (exp(x), [2 * math.exp(0.7)]),
        (log(x), [2 / 0.7]),
        (sin(x), [2 * math.cos(0.7)]),
        (cos(x), [-2 * math.sin(0.7)]),
    ):
        got = pull_back(node, g)
        assert all(isinstance(part, Var) for part in got)
        assert [part.value for part in got] == pytest.approx(right)


def test_the_gradient_of_a_function_of_three_variables():
    x, y, z = Var(1.5), Var(0.5), Var(-2.0)
    got = grad(x * y + sin(x * z) / y, [x, y, z])
    c, s = math.cos(-3.0), math.sin(-3.0)
    right = [0.5 + c * -2 / 0.5, 1.5 - s / 0.25, c * 1.5 / 0.5]
    assert [g.value for g in got] == pytest.approx(right)


def test_inputs_that_are_not_used_and_nodes_in_the_middle():
    x, other = Var(3.0), Var(5.0)
    middle = x * x
    y = middle * middle + x
    assert [g.value for g in grad(y, [other, middle, y, x])] == [0, 18, 1, 109]
    assert [g.value for g in grad(x, [x, other])] == [1, 0]


def test_a_node_that_is_used_many_times_is_visited_once():
    x = Var(1.0)
    y = x
    for _ in range(60):
        y = (y + y) * 0.5
    assert made(lambda: grad(y, [x])) < 2000
    assert grad(y, [x])[0].value == 1.0


def test_a_long_chain_needs_no_recursion():
    x = Var(0.5)
    y = x
    for _ in range(5000):
        y = y + x * 0.001
    first = grad(y * y, [x])[0]
    assert first.value == pytest.approx(2 * 3.0 * 6.0)
    assert grad(first, [x])[0].value == pytest.approx(2 * 6.0**2)


def test_powers_can_be_differentiated_until_nothing_is_left():
    assert derivatives(lambda x: x**3, 2.0, 5) == [12, 12, 6, 0, 0]
    assert derivatives(lambda x: x**2, 0.0, 3) == [0, 2, 0]
    assert derivatives(lambda x: 1 / x, 2.0, 3) == pytest.approx(
        [-1 / 4, 2 / 8, -6 / 16]
    )


def test_higher_derivatives_of_all_functions():
    assert derivatives(lambda x: exp(sin(x)), 0.0, 6) == pytest.approx(
        [1, 1, 0, -3, -8, -3]
    )
    assert derivatives(log, 0.5, 4) == pytest.approx([2, -4, 16, -96])
    s, c = math.sin(1.1), math.cos(1.1)
    assert derivatives(cos, 1.1, 4) == pytest.approx([-s, -c, s, c])


def test_hessian_times_a_vector_agrees_with_the_matrix():
    def f(x, y, z):
        return x**2 * y + exp(y * z) + x / z

    x, y, z = 0.5, -1.0, 2.0
    e = math.exp(y * z)
    H = [
        [2 * y, 2 * x, -1 / z**2],
        [2 * x, z**2 * e, e + y * z * e],
        [-1 / z**2, e + y * z * e, y**2 * e + 2 * x / z**3],
    ]
    for v in ([1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.3, -2.0, 5.0]):
        right = [sum(a * b for a, b in zip(row, v)) for row in H]
        assert hessian_times(f, [x, y, z], v) == pytest.approx(right)


def chain(*x):
    """Neighbors want to be equal to each other's square."""
    return sum(
        (100 * (b - a**2) ** 2 + (1 - a) ** 2 for a, b in zip(x, x[1:])), Var(0.0)
    )


def test_the_product_costs_a_fixed_multiple_of_the_function():
    for n in (5, 100):
        x, v = [0.9 + 0.001 * i for i in range(n)], [1.0] * n
        once = made(lambda: chain(*map(Var, x)))
        assert made(lambda: hessian_times(chain, x, v)) <= 60 * once


def test_newton_needs_one_step_for_a_quadratic_function():
    def bowl(x, y, z):
        return 3 * x**2 + x * y + y**2 + 5 * (z - 2) ** 2 - y

    start = [10.0, -20.0, 30.0]
    assert newton(bowl, start, 0) == start
    assert newton(bowl, start, 1) == pytest.approx([-1 / 11, 6 / 11, 2.0])
    assert start == [10.0, -20.0, 30.0]


def test_newton_finds_the_end_of_a_curved_valley():
    assert newton(chain, [-1.2, 1.0], 1) == pytest.approx([-1.1752809, 1.3806742])
    assert newton(chain, [-1.2, 1.0], 6) == pytest.approx([1.0, 1.0], abs=1e-9)
    x = newton(chain, [1.0 + 0.02 * (-1) ** i for i in range(12)], 7)
    assert x == pytest.approx([1.0] * 12, abs=1e-9)
