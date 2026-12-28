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
        ...

    def eval(self) -> "TrainableModule":
        """The same as train(False)."""
        ...


@contextmanager
def evaluating(model: TrainableModule):
    """Puts the model into evaluation mode for a with block,
    and gives each module its own mode back afterwards."""
    ...
