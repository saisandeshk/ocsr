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
    ...
