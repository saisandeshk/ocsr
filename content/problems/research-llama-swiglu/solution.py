import re
from collections.abc import Callable

import numpy as np

Rule = tuple[str, str | list[str], Callable[[np.ndarray], np.ndarray] | None]


def translate(
    weights: dict[str, np.ndarray], rules: list[Rule]
) -> dict[str, np.ndarray]:
    """The weights under their new names.
    A name without a rule, or a rule without a name, is an error.

    A rule: old name with {} for a number, new name or a list of names,
    a function for the array or None.
    """
    patterns = [
        re.compile(re.escape(old).replace(r"\{\}", r"(\d+)")) for old, _, _ in rules
    ]
    result, used = {}, set()
    for name, array in weights.items():
        fits = next(
            ((i, m) for i, p in enumerate(patterns) if (m := p.fullmatch(name))), None
        )
        if fits is None:
            raise ValueError(f"no rule for {name}")
        i, match = fits
        used.add(i)
        _, new, change = rules[i]
        names = [
            n.format(*match.groups()) for n in ([new] if isinstance(new, str) else new)
        ]
        parts = np.split(change(array) if change else array, len(names))
        for n, part in zip(names, parts):
            if n in result:
                raise ValueError(f"{n} is given twice")
            result[n] = part
    for i, (old, _, _) in enumerate(rules):
        if i not in used:
            raise ValueError(f"nothing in the file fits the rule {old}")
    return result
