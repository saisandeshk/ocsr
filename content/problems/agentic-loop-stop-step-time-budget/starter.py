from itertools import accumulate


def find_loop_stop(
    steps: list[tuple[float, str]], max_steps: int, max_seconds: float
) -> tuple[int, str]:
    """The step at which a run ends, from 1, and the reason.

    steps are (seconds since the start, action).
    """
    ...


def tokens_read(prompt_tokens: int, turn_tokens: list[int]) -> list[int]:
    """How many tokens each call reads: the prompt and all turns before it."""
    ...


def calls_within(prompt_tokens: int, turn_tokens: list[int], max_tokens: int) -> int:
    """How many calls can be made with max_tokens read in total."""
    ...
