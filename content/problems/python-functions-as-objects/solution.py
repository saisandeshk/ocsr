from collections.abc import Callable


def pipeline(*steps: Callable) -> Callable:
    """A new function that passes its input through all steps,
    from the first to the last."""
    first, *rest = steps or (lambda value: value,)

    def run(*args, **kwargs):
        value = first(*args, **kwargs)
        for step in rest:
            value = step(value)
        return value

    return run
