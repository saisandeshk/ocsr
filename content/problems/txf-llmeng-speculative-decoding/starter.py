from collections.abc import Callable


def lookup_draft(tokens: list, n: int, most: int) -> list:
    """What followed when the last n tokens came up before, at the latest such place:
    at most `most` tokens."""
    ...


def generate(
    model: Callable[[list], list], prompt: list, new: int, n: int, most: int
) -> tuple[list, int]:
    """The prompt with `new` tokens after it, as the model would write them alone,
    and the number of its runs.

    model(tokens) returns for every position the token that it would write next.
    """
    ...
