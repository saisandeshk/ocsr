from collections.abc import Callable


def lookup_draft(tokens: list, n: int, most: int) -> list:
    """What followed when the last n tokens came up before, at the latest such place:
    at most `most` tokens."""
    key = tokens[-n:]
    for start in range(len(tokens) - n - 1, -1, -1):
        if tokens[start : start + n] == key:
            return tokens[start + n : start + n + most]
    return []


def generate(
    model: Callable[[list], list], prompt: list, new: int, n: int, most: int
) -> tuple[list, int]:
    """The prompt with `new` tokens after it, as the model would write them alone,
    and the number of its runs.

    model(tokens) returns for every position the token that it would write next.
    """
    text, runs = list(prompt), 0
    while len(text) < len(prompt) + new:
        draft = lookup_draft(text, n, most)
        wanted = model(text + draft)[len(text) - 1 :]
        runs += 1
        kept = 0
        while kept < len(draft) and draft[kept] == wanted[kept]:
            kept += 1
        text += draft[:kept] + [wanted[kept]]
    return text[: len(prompt) + new], runs
