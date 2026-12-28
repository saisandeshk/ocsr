import string
from collections import Counter


def normalize_answer(s: str) -> str:
    """Small letters, no punctuation, none of the words a, an, the,
    and single spaces."""
    ...


def exact_match(prediction: str, golds: list[str]) -> float:
    """1.0 if the prediction equals one of the references after
    normalizing, or else 0.0."""
    ...


def token_f1(prediction: str, gold: str) -> float:
    """The harmonic mean of precision and recall of the words, from 0.0 to 1.0."""
    ...
