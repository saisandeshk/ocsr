import math
from collections import Counter


def matches(candidate: list[str], reference: list[str], n: int) -> tuple[int, int]:
    """How many pieces of n words of the candidate stand in the reference too,
    and how many it has."""
    ...


def bleu(
    candidates: list[list[str]], references: list[list[str]], max_n: int = 4
) -> float:
    """The BLEU score of a collection of sentences, each with one reference."""
    ...
