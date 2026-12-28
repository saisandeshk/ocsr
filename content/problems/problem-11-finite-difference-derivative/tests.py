import math

from _load import load_solution

mod = load_solution(__file__)
Dual, derivative = mod.Dual, mod.derivative
close = math.isclose


def is_dual(d, value, slope):
    return close(d.value, value, abs_tol=1e-12) and close(d.slope, slope, abs_tol=1e-12)


def test_sums_and_differences():
    a, b = Dual(3.0, 1.0), Dual(5.0, -2.0)
    assert is_dual(a + b, 8, -1) and is_dual(a - b, -2, 3) and is_dual(-a, -3, -1)


def test_products_follow_the_product_rule():
    assert is_dual(Dual(3.0, 1.0) * Dual(5.0, -2.0), 15, 5 - 6)


def test_quotients_follow_the_quotient_rule():
    assert is_dual(Dual(3.0, 1.0) / Dual(5.0, -2.0), 0.6, (5 + 6) / 25)


def test_plain_numbers_work_on_both_sides():
    a = Dual(4.0, 3.0)
    assert (
        is_dual(a + 1, 5, 3)
        and is_dual(1 + a, 5, 3)
        and is_dual(a - 1, 3, 3)
        and is_dual(1 - a, -3, -3)
    )
    assert (
        is_dual(a * 2, 8, 6)
        and is_dual(2 * a, 8, 6)
        and is_dual(a / 2, 2, 1.5)
        and is_dual(8 / a, 2, -8 * 3 / 16)
    )


def test_powers_and_functions():
    a = Dual(2.0, 3.0)
    assert (
        is_dual(a**3, 8, 36)
        and is_dual(a**0.5, math.sqrt(2), 3 / (2 * math.sqrt(2)))
        and is_dual(a**-1, 0.5, -0.75)
    )
    assert is_dual(a.exp(), math.exp(2), 3 * math.exp(2)) and is_dual(
        a.log(), math.log(2), 1.5
    )
    assert is_dual(a.sin(), math.sin(2), 3 * math.cos(2))


def test_a_function_in_a_function():
    got = derivative(lambda x: (x * x + 1).log().sin(), 0.7)
    assert close(got, math.cos(math.log(1.49)) * 1.4 / 1.49)


def test_it_goes_through_loops_and_conditions():
    def f(x):
        y = 1.0
        for _ in range(5):
            y = y * x
        return y if x.value > 0 else -y

    assert close(derivative(f, 2.0), 80) and close(derivative(f, -2.0), -80)


def test_a_constant_has_no_slope():
    assert derivative(lambda x: 7.0, 3.0) == 0 and derivative(lambda x: x, 3.0) == 1


def test_the_error_does_not_come_from_a_distance():
    x = 1.234
    f = lambda x: (x.exp() / (1 + x.exp())) ** 2
    s = math.exp(x) / (1 + math.exp(x))
    assert close(derivative(f, x), 2 * s * s * (1 - s), rel_tol=1e-14)


def test_the_operands_stay_as_they_are():
    a, b = Dual(3.0, 1.0), Dual(5.0, -2.0)
    (a + b) * a / b - a
    assert (a.value, a.slope, b.value, b.slope) == (3, 1, 5, -2)
