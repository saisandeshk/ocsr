def inner_width(width: int, step: int = 256) -> int:
    """Two thirds of four times the width, cut to a whole number,
    and rounded up to a multiple of `step`."""
    ...


def count(width: int, blocks: int, vocab: int) -> int:
    """The weights of a model in the style of Llama whose output uses the table
    of word vectors."""
    ...


def widest(budget: int, blocks: int, vocab: int, step: int = 64) -> int:
    """The largest width, a multiple of `step`,
    with which the model stays within the budget, or 0."""
    ...
