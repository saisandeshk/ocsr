def trim(messages: list[dict], limit: int, keep: int) -> list[dict]:
    """The conversation with at most `limit` tokens: old tool answers emptied first,
    then old turns taken out."""
    system, *rest = (dict(x) for x in messages)

    def size() -> int:
        return system["size"] + sum(x["size"] for x in rest)

    answers = [x for x in rest if x["role"] == "tool"]
    for x in answers[: len(answers) - keep] if keep < len(answers) else []:
        if size() <= limit:
            break
        if x["size"] > 3:
            x.update(text="[removed]", size=3)
    while size() > limit:
        turns = [i for i, x in enumerate(rest) if x["role"] == "user"]
        if len(turns) < 2:
            raise ValueError("the last turn alone is too long")
        rest = rest[turns[1] :]
    return [system, *rest]
