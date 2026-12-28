def build_few_shot_prompt(
    examples: list[tuple[str, str]], query: str, sep: str = "\n\n"
) -> str:
    """The solved examples and then the query with its answer left open,
    with sep between them."""
    pieces = [f"{x} => {y}" for x, y in examples]
    return sep.join([*pieces, f"{query} =>"])


def read_answer(completion: str, sep: str = "\n\n") -> str:
    """What the model wrote before the first sep, without white space around it."""
    answer, _, _ = completion.partition(sep)
    return answer.strip()
