from contextlib import contextmanager

from _load import load_solution

Module = load_solution("dl-training-module-base-class").Module


class TrainableModule(Module):
    """A module that knows whether it is being trained.

    Its children are of this type too.
    """

    def __init__(self):
        super().__init__()
        self.training = True

    def train(self, mode: bool = True) -> "TrainableModule":
        """Sets the mode of this module and of all below it, and returns this module."""
        self.training = mode
        for child in self._modules.values():
            child.train(mode)
        return self

    def eval(self) -> "TrainableModule":
        """The same as train(False)."""
        return self.train(False)


def everything(module: TrainableModule):
    """The module and all below it, one after the other."""
    yield module
    for child in module._modules.values():
        yield from everything(child)


@contextmanager
def evaluating(model: TrainableModule):
    """Puts the model into evaluation mode for a with block,
    and gives each module its own mode back afterwards."""
    before = [(module, module.training) for module in everything(model)]
    model.eval()
    try:
        yield model
    finally:
        for module, mode in before:
            module.training = mode
