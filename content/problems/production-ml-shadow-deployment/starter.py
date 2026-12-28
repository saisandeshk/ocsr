import copy
from collections.abc import Callable

Model = Callable[[dict], float]


class Shadow:
    """Answers with the live model, and writes down what the candidate
    would have said."""

    def __init__(self, live: Model, candidate: Model):
        ...

    def __call__(self, request: dict) -> float:
        """What the live model says."""
        ...

    def report(self, tolerance: float) -> dict:
        """requests, errors, and the share of the requests without an error
        in which both agree."""
        ...
