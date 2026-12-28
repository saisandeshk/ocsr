def inner_width(width: int, step: int = 256) -> int:
    """Two thirds of four times the width, cut to a whole number,
    and rounded up to a multiple of `step`."""
    return -(-(8 * width // 3) // step) * step


def count(width: int, blocks: int, vocab: int) -> int:
    """The weights of a model in the style of Llama whose output uses the table
    of word vectors."""
    block = 4 * width**2 + 3 * width * inner_width(width) + 2 * width
    return vocab * width + blocks * block + width


def widest(budget: int, blocks: int, vocab: int, step: int = 64) -> int:
    """The largest width, a multiple of `step`,
    with which the model stays within the budget, or 0."""
    width = 0
    while count(width + step, blocks, vocab) <= budget:
        width += step
    return width
