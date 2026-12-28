def training_operations(
    weights: float, layers: int, width: int, context: int, tokens: float
) -> float:
    """The operations of a whole training on so many tokens,
    in texts of `context` tokens."""
    ...


def days(operations: float, cards: int, peak: float, share: float) -> float:
    """How long it takes if each card reaches this share of its peak
    of operations per second."""
    ...


def attention_share(weights: float, layers: int, width: int, context: int) -> float:
    """Which part of the operations goes into comparing tokens
    with each other, from 0 to 1."""
    ...
