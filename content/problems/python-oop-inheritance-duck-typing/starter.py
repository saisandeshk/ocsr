from collections.abc import Iterable
from typing import Any


class Mean:
    """The mean of what each example counts. Children say with score() what that is."""

    def __init__(self):
        ...

    def update(self, predictions: list, targets: list) -> None:
        """Takes in a batch."""
        ...

    def value(self) -> float:
        """The mean over all examples so far."""
        ...

    def score(self, prediction: Any, target: Any) -> float:
        """What a single example counts."""
        ...


class Accuracy(Mean):
    """The share of right predictions."""


class MeanAbsoluteError(Mean):
    """How far off the predictions are on average."""


def evaluate(
    measures: dict[str, Any], batches: Iterable[tuple[list, list]]
) -> dict[str, Any]:
    """The value of each measure over all batches.

    A measure is anything with update() and value().
    """
    ...
