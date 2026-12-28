from _load import load_solution

Module = load_solution("dl-training-module-base-class").Module


class Sequential(Module):
    """Layers in a row: the output of each is the input of the next.

    A layer is a module with forward and backward.
    """

    def __init__(self, *layers):
        """Keeps the layers in self.layers, and registers each as a child
        under its number."""
        super().__init__()
        self.layers = list(layers)
        for i, layer in enumerate(layers):
            self.register_module(str(i), layer)

    def forward(self, x):
        """The output of the last layer for this input of the first."""
        for layer in self.layers:
            x = layer.forward(x)
        return x

    def backward(self, grad_output):
        """The gradient for the input of the first layer,
        from the gradient for the output of the last."""
        for layer in reversed(self.layers):
            grad_output = layer.backward(grad_output)
        return grad_output
