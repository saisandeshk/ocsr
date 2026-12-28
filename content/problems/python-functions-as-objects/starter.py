from collections.abc import Callable


def pipeline(*steps: Callable) -> Callable:
    """A new function that passes its input through all steps,
    from the first to the last."""
    ...
