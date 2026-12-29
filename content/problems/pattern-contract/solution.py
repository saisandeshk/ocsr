from collections.abc import Callable
from itertools import product


def first_difference(
    make: Callable[[], object],
    reference: Callable[[], object],
    calls: list[tuple],
    longest: int,
) -> list[tuple] | None:
    """The shortest sequence of calls with which the two objects behave differently."""
    for length in range(1, longest + 1):
        for sequence in product(calls, repeat=length):
            new, old = make(), reference()
            # No list, so that nothing happens after the first difference.
            if any(not _agree(_result(new, c), _result(old, c)) for c in sequence):
                return list(sequence)
    return None


def _result(thing, call):
    """Whether the call has failed, and its value or its error."""
    name, *arguments = call
    try:
        return False, getattr(thing, name)(*arguments)
    except Exception as error:
        return True, error


def _agree(new, old):
    if old[0]:
        return new[0] and isinstance(new[1], type(old[1]))
    return not new[0] and bool(new[1] == old[1])
