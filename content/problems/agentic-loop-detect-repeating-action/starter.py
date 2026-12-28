from collections import deque

Action = tuple[str, str]


def detect_repeating_action(
    actions: list[Action], window: int, repeat_threshold: int
) -> int | None:
    """The first step, from 1, whose action stands repeat_threshold times among
    the last window ones."""
    ...


def repeated_block(actions: list[Action], times: int) -> int | None:
    """The length of the smallest block that ends the log times times in a row."""
    ...
