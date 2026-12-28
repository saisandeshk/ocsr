import math


def gain(without: list[float], unanswered: list[float], answered: list[float]) -> float:
    """How much the answer of the tool lowers the loss on the tokens that follow."""
    ...


def annotate(text: str, calls: list[dict], least: float) -> str:
    """The text with those calls written into it that help by at least `least`."""
    ...
