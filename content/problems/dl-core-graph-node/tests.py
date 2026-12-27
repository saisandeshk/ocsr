import math

from _load import load_solution

Value = load_solution(__file__).Value


def test_a_sum_and_a_product_have_the_right_numbers():
    assert (Value(2.0) + Value(3.0)).data == 5.0
    assert (Value(2.0) * Value(3.0)).data == 6.0
    assert abs(Value(0.5).tanh().data - math.tanh(0.5)) < 1e-12


def test_each_knows_what_it_was_made_from():
    a, b = Value(2.0), Value(3.0)
    assert (a + b)._prev == {a, b}
    assert (a * b)._prev == {a, b}
    assert a.tanh()._prev == {a}
    assert a._prev == set()


def test_nothing_flows_before_it_is_asked_for():
    a, b = Value(2.0), Value(3.0)
    c = a * b
    c.grad = 1.0
    assert (a.grad, b.grad) == (0.0, 0.0)


def test_a_sum_hands_its_gradient_on_as_it_is():
    a, b = Value(2.0), Value(3.0)
    c = a + b
    c.grad = 7.0
    c._backward()
    assert (a.grad, b.grad) == (7.0, 7.0)


def test_a_product_gives_each_factor_the_other_one():
    a, b = Value(2.0), Value(3.0)
    c = a * b
    c.grad = 10.0
    c._backward()
    assert (a.grad, b.grad) == (30.0, 20.0)


def test_tanh_multiplies_by_its_slope():
    a = Value(0.5)
    c = a.tanh()
    c.grad = 2.0
    c._backward()
    h = 1e-6
    slope = (math.tanh(0.5 + h) - math.tanh(0.5 - h)) / (2 * h)
    assert abs(a.grad - 2.0 * slope) < 1e-8


def test_a_value_on_both_sides_gets_both_shares():
    x = Value(3.0)
    total = x + x
    total.grad = 1.0
    total._backward()
    assert x.grad == 2.0

    x = Value(3.0)
    square = x * x
    square.grad = 1.0
    square._backward()
    assert x.grad == 6.0


def test_a_gradient_that_is_there_already_is_added_to():
    a, b = Value(2.0), Value(3.0)
    a.grad = 100.0
    c = a + b
    c.grad = 1.0
    c._backward()
    assert a.grad == 101.0


def test_ordinary_numbers_may_stand_on_either_side():
    a = Value(4.0)
    assert (a + 1).data == (1 + a).data == 5.0
    c = 2 * a
    c.grad = 1.0
    c._backward()
    assert c.data == 8.0
    assert a.grad == 2.0
