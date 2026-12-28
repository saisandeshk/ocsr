def in_common(candidate: list[str], reference: list[str]) -> list[str]:
    """The longest list of words that stands in both texts in the same order,
    with any gaps."""
    ...


def rouge_l(candidate: list[str], reference: list[str]) -> tuple[float, float, float]:
    """Precision, recall and their harmonic mean for the words that both texts
    have in common."""
    ...
