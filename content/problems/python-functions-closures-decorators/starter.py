from collections.abc import Callable


def remember(function: Callable) -> Callable:
    """The same function with a memory: for arguments that it has seen,
    it returns the stored answer.

    The new function has the dict with its answers as .answers.
    """
    ...
