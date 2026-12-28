from collections import deque

Action = tuple[str, str]


def detect_repeating_action(
    actions: list[Action], window: int, repeat_threshold: int
) -> int | None:
    """The first step, from 1, whose action stands repeat_threshold times among
    the last window ones."""
    recent = deque(maxlen=window)
    for step, action in enumerate(actions, start=1):
        recent.append(action)
        if recent.count(action) >= repeat_threshold:
            return step
    return None


def repeated_block(actions: list[Action], times: int) -> int | None:
    """The length of the smallest block that ends the log times times in a row."""
    for p in range(1, len(actions) // times + 1):
        tail = actions[-p * times :]
        if tail[p:] == tail[:-p]:
            return p
    return None
