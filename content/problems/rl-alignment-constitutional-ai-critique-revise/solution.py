from collections.abc import Callable

Critique = Callable[[str, str], str | None]
Rewrite = Callable[[str, str, str], str]


def revise(
    answer: str, rules: list[str], critique: Critique, rewrite: Rewrite, rounds: int
) -> tuple[str, bool]:
    """The answer after at most so many rounds through all rules,
    and whether the last round found nothing."""
    for _ in range(rounds):
        clean = True
        for rule in rules:
            problem = critique(answer, rule)
            if problem is not None:
                answer = rewrite(answer, rule, problem)
                clean = False
        if clean:
            return answer, True
    return answer, False


def preference_pairs(
    prompts: list[str],
    draft: Callable[[str], str],
    rules: list[str],
    critique: Critique,
    rewrite: Rewrite,
    rounds: int,
) -> list[dict[str, str]]:
    """A dict with "prompt", "chosen" and "rejected" for each prompt whose answer was
    changed and is clean now."""
    pairs = []
    for prompt in prompts:
        first = draft(prompt)
        last, clean = revise(first, rules, critique, rewrite, rounds)
        if clean and last != first:
            pairs.append({"prompt": prompt, "chosen": last, "rejected": first})
    return pairs
