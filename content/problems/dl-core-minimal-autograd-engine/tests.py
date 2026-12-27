import math

from _load import load_solution

backward = load_solution(__file__).backward
Value = load_solution("dl-core-graph-node").Value


def near(a, b):
    return abs(a - b) < 1e-9


def test_a_sum_and_a_product():
    a, b = Value(2.0), Value(3.0)
    backward(a + b)
    assert (a.grad, b.grad) == (1.0, 1.0)

    a, b = Value(2.0), Value(3.0)
    c = a * b
    backward(c)
    assert c.grad == 1.0
    assert (a.grad, b.grad) == (3.0, 2.0)


def test_slopes_multiply_along_the_way():
    x = Value(5.0)
    y = x * 2
    z = y * 3
    backward(z)
    assert (y.grad, x.grad) == (3.0, 6.0)


def test_a_value_waits_until_it_has_all_of_its_gradient():
    # a = 2c is used in a product and in a sum, so it hands on 2 * (b + 1).
    c, b = Value(1.0), Value(3.0)
    a = c * 2
    backward(a * b + a)
    assert (a.grad, c.grad, b.grad) == (4.0, 8.0, 2.0)


def test_a_square_and_more():
    # y = x^3 + 2x at 3: the slope is 3 * 9 + 2.
    x = Value(3.0)
    y = x * x * x + x * 2
    backward(y)
    assert y.data == 33.0
    assert x.grad == 29.0


def test_a_neuron_agrees_with_the_measured_slopes():
    def neuron(x, w, b):
        return math.tanh(x * w + b)

    at, h = (0.5, -3.0, 2.0), 1e-6
    values = [Value(v) for v in at]
    x, w, b = values
    backward((x * w + b).tanh())
    for i, v in enumerate(values):
        up, down = list(at), list(at)
        up[i] += h
        down[i] -= h
        assert abs(v.grad - (neuron(*up) - neuron(*down)) / (2 * h)) < 1e-8


def test_a_second_call_adds_the_same_again_to_the_leaves():
    x = Value(5.0)
    y = x * 2
    z = y * 3
    backward(z)
    backward(z)
    assert (z.grad, y.grad) == (1.0, 3.0)
    assert x.grad == 12.0


def test_gradients_of_two_losses_add_up_in_a_shared_weight():
    w = Value(2.0)
    backward(w * 5)
    backward(w * 7)
    assert w.grad == 12.0


def test_a_loss_that_was_added_up_in_a_long_loop():
    w, total = Value(1.0), Value(0.0)
    for _ in range(10_000):
        total = total + w
    backward(total)
    assert w.grad == 10_000.0


def test_with_this_a_neuron_learns():
    # y = tanh(2x - 1), from five points.
    points = [(x, math.tanh(2 * x - 1)) for x in (-1.0, -0.5, 0.0, 0.5, 1.0)]
    w, b = Value(0.0), Value(0.0)
    for _ in range(3000):
        loss = Value(0.0)
        for x, y in points:
            off = (w * x + b).tanh() + -y
            loss = loss + off * off
        w.grad = b.grad = 0.0
        backward(loss)
        w.data -= 0.2 * w.grad
        b.data -= 0.2 * b.grad
    assert abs(w.data - 2) < 0.01
    assert abs(b.data + 1) < 0.01
