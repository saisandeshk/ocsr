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
    prompt = f"Q: {question}\nA:"
    if count(prompt) > budget:
        raise ValueError(
            f"The question alone needs {count(prompt)} of {budget} tokens."
        )
    chosen = [prompt]
    for asked, steps, answer in examples:
        longer = [f"Q: {asked}\nA: {steps} The answer is {answer}.", *chosen]
        if count("\n\n".join(longer)) <= budget:
            chosen = longer
    return "\n\n".join(chosen)
