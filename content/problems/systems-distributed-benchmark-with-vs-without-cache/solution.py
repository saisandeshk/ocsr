def words_read(prompt: int, new: int, cache: bool, window: int | None = None) -> int:
    """How many words go through the network while it writes `new` words after a prompt
    of `prompt` words.

    window: the most words that it can look at, or None if there is no limit.
    """
    total = 0
    for step in range(new):
        length = prompt + step
        seen = length if window is None else min(length, window)
        kept = cache and step > 0 and seen == length
        total += 1 if kept else seen
    return total


def times_less(prompt: int, new: int, window: int | None = None) -> float:
    """How many times less work the cache makes of it."""
    return words_read(prompt, new, False, window) / words_read(
        prompt, new, True, window
    )
