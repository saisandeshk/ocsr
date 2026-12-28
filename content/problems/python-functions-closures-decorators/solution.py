import functools
from collections.abc import Callable


def remember(function: Callable) -> Callable:
    """The same function with a memory: for arguments that it has seen,
    it returns the stored answer.

    The new function has the dict with its answers as .answers.
    """
    answers: dict = {}

    @functools.wraps(function)
    def new(*args, **kwargs):
        key = args, tuple(sorted(kwargs.items()))
        if key not in answers:
            answers[key] = function(*args, **kwargs)
        return answers[key]

    new.answers = answers
    return new
