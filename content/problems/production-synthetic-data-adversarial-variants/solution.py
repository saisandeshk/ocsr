from collections.abc import Callable
from functools import cache


def robustness(
    model: Callable[[str], str],
    examples: list[tuple[str, str]],
    changes: dict[str, Callable[[str], str]],
) -> tuple[float, float, dict[str, float | None]]:
    """The share that is right, the share that stays right with every change,
    and what each change breaks."""
    ask = cache(model)
    right = [(text, answer) for text, answer in examples if ask(text) == answer]
    steady = set(range(len(right)))
    broken = {}
    for name, change in changes.items():
        changed = [(i, change(text), answer) for i, (text, answer) in enumerate(right)]
        changed = [(i, new, answer) for i, new, answer in changed if new != right[i][0]]
        wrong = {i for i, new, answer in changed if ask(new) != answer}
        steady -= wrong
        broken[name] = len(wrong) / len(changed) if changed else None
    return len(right) / len(examples), len(steady) / len(examples), broken
