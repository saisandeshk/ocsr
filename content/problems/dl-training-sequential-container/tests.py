import numpy as np

from _load import load_solution

_module = load_solution(__file__)
Sequential = _module.Sequential
Module = load_solution("dl-training-module-base-class").Module


class Add(Module):
    def __init__(self, value):
        super().__init__()
        self.value = np.array(value)
        self.register_parameter("value", self.value)

    def forward(self, x):
        return x + self.value

    def backward(self, grad_output):
        return grad_output


class Times(Add):
    def forward(self, x):
        return x * self.value

    def backward(self, grad_output):
        return grad_output * self.value


class Square(Module):
    def forward(self, x):
        self.x = x
        return x**2

    def backward(self, grad_output):
        return 2 * self.x * grad_output


class Matrix(Module):
    def __init__(self, weight):
        super().__init__()
        self.weight = weight

    def forward(self, x):
        return x @ self.weight

    def backward(self, grad_output):
        return grad_output @ self.weight.T


def test_each_layer_gets_the_output_of_the_one_before():
    assert Sequential(Add(3.0), Times(2.0)).forward(5.0) == 16


def test_the_order_of_the_layers_counts():
    assert Sequential(Times(2.0), Add(3.0)).forward(5.0) == 13
    assert Sequential(Add(1.0), Square(), Times(10.0)).forward(2.0) == 90


def test_the_gradient_goes_back_from_the_last_to_the_first():
    # y = (2 (x + 1))^2 at x = 2: the slope is 8 (x + 1) = 24.
    model = Sequential(Add(1.0), Times(2.0), Square())
    model.forward(2.0)
    assert model.backward(1.0) == 24
    assert model.backward(-0.5) == -12


def test_only_the_reverse_order_fits_the_shapes():
    rng = np.random.default_rng(0)
    model = Sequential(
        Matrix(rng.normal(size=(2, 3))), Square(), Matrix(rng.normal(size=(3, 4)))
    )
    x, grad_output, h = rng.normal(size=2), rng.normal(size=4), 1e-6
    want = [
        (model.forward(x + h * e) - model.forward(x - h * e)) @ grad_output / (2 * h)
        for e in np.eye(2)
    ]
    model.forward(x)
    assert np.allclose(model.backward(grad_output), want)


def test_without_layers_everything_passes():
    assert Sequential().forward(42) == 42
    assert Sequential().backward(7) == 7


def test_the_layers_are_registered_under_their_numbers():
    layers = [Add(1.0), Square(), Times(3.0)]
    model = Sequential(*layers)
    assert model.layers == layers
    assert model._modules == {"0": layers[0], "1": layers[1], "2": layers[2]}


def test_the_parameters_of_all_layers_are_found():
    model = Sequential(Add(1.0), Sequential(Times(2.0), Square(), Add(3.0)), Times(4.0))
    assert [float(p) for p in model.parameters()] == [1, 2, 3, 4]


def test_a_sequential_can_be_a_layer():
    # y = ((x + 1) * 2)^2 again, in two parts
    model = Sequential(Sequential(Add(1.0), Times(2.0)), Sequential(Square()))
    assert model.forward(2.0) == 36
    assert model.backward(1.0) == 24


def test_two_models_keep_their_layers_apart():
    a, b = Sequential(Add(1.0)), Sequential(Add(2.0), Add(3.0))
    assert len(a.layers) == 1
    assert len(a.parameters()) == 1
    assert len(b.parameters()) == 2
