import re


def final_number(text: str) -> float | None:
    """The number that the text gives as its answer: from a box, after "answer is",
    or the last one."""
    ...


def accuracy(texts: list[str], answers: list[float]) -> float:
    """The share of texts whose number is the right answer."""
    ...
