def build_few_shot_prompt(
    examples: list[tuple[str, str]], query: str, sep: str = "\n\n"
) -> str:
    """The solved examples and then the query with its answer left open,
    with sep between them."""
    ...


def read_answer(completion: str, sep: str = "\n\n") -> str:
    """What the model wrote before the first sep, without white space around it."""
    ...
