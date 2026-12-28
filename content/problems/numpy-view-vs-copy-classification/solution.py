import numbers
from typing import Any


def is_copy(key: Any) -> bool:
    """Whether a[key] is a copy (True) or a view (False).

    key: what stands in the brackets, a tuple if it has commas.
    """

    def regular(part):
        if isinstance(
            part, bool
        ):  # a truth value, although Python counts it among the whole numbers
            return False
        return (
            part is None
            or part is Ellipsis
            or isinstance(part, (slice, numbers.Integral))
        )

    parts = key if isinstance(key, tuple) else (key,)
    return not all(regular(part) for part in parts)
