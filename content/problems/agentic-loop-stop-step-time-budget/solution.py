from itertools import accumulate


def find_loop_stop(
    steps: list[tuple[float, str]], max_steps: int, max_seconds: float
) -> tuple[int, str]:
    """The step at which a run ends, from 1, and the reason.

    steps are (seconds since the start, action).
    """
    for number, (elapsed, action) in enumerate(steps, start=1):
        if action == "finish":
            return number, "FINISHED"
        if number >= max_steps:
            return number, "STEP_BUDGET"
        if elapsed >= max_seconds:
            return number, "TIME_BUDGET"
    return len(steps), "RUNNING"


def tokens_read(prompt_tokens: int, turn_tokens: list[int]) -> list[int]:
    """How many tokens each call reads: the prompt and all turns before it."""
    return list(accumulate(turn_tokens, initial=prompt_tokens))[: len(turn_tokens)]


def calls_within(prompt_tokens: int, turn_tokens: list[int], max_tokens: int) -> int:
    """How many calls can be made with max_tokens read in total."""
    totals = accumulate(tokens_read(prompt_tokens, turn_tokens))
    return sum(total <= max_tokens for total in totals)
