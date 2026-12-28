from collections.abc import Callable


def build_prompt(
    examples: list[tuple[str, str, str]],
    question: str,
    budget: int,
    count: Callable[[str], int],
) -> str:
    """A prompt with as many examples as fit, the most useful one last,
    and the question with an open answer.

    examples: (question, steps, answer), the most useful one first.
    count(text): its number of tokens.
    """
    ...
