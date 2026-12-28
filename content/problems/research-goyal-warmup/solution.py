def learning_rate(
    epoch: float,
    batch: int,
    base: float = 0.1,
    reference: int = 256,
    warmup: float = 5,
    drops: tuple[float, ...] = (30, 60, 80),
) -> float:
    """The learning rate for a large batch after so many epochs,
    which may be a fraction.

    base: the rate that suits a batch of reference images.
    warmup: how many epochs the rate grows.
    drops: the epochs from which on it is divided by 10 once more.
    """
    target = base * batch / reference
    if epoch < warmup:
        return base + (target - base) * epoch / warmup
    return target / 10 ** sum(epoch >= drop for drop in drops)
