from collections.abc import Iterable
from typing import Any


class Mean:
    """The mean of what each example counts. Children say with score() what that is."""

    def __init__(self):
        self.total, self.count = 0.0, 0

    def update(self, predictions: list, targets: list) -> None:
        """Takes in a batch."""
        for prediction, target in zip(predictions, targets, strict=True):
            self.total += self.score(prediction, target)
            self.count += 1

    def value(self) -> float:
        """The mean over all examples so far."""
        return self.total / self.count if self.count else float("nan")

    def score(self, prediction: Any, target: Any) -> float:
        """What a single example counts."""
        raise NotImplementedError(
            f"{type(self).__name__} does not say what an example counts"
        )


class Accuracy(Mean):
    """The share of right predictions."""

    def score(self, prediction, target):
        return prediction == target


class MeanAbsoluteError(Mean):
    """How far off the predictions are on average."""

    def score(self, prediction, target):
        return abs(prediction - target)


def evaluate(
    measures: dict[str, Any], batches: Iterable[tuple[list, list]]
) -> dict[str, Any]:
    """The value of each measure over all batches.

    A measure is anything with update() and value().
    """
    for predictions, targets in batches:
        for measure in measures.values():
            measure.update(predictions, targets)
    return {name: measure.value() for name, measure in measures.items()}
