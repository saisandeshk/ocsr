def words_read(prompt: int, new: int, cache: bool, window: int | None = None) -> int:
    """How many words go through the network while it writes `new` words after a prompt
    of `prompt` words.

    window: the most words that it can look at, or None if there is no limit.
    """
    ...


def times_less(prompt: int, new: int, window: int | None = None) -> float:
    """How many times less work the cache makes of it."""
    ...
