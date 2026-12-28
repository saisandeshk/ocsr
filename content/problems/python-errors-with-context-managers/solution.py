from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any


@contextmanager
def temporarily(obj: Any, **changes: Any) -> Iterator[Any]:
    """For the length of a with block, the attributes of obj have these values.

    Afterwards all is as it was.
    """
    # Only what the object has itself.
    # The rest comes from its class, and should come from there again.
    before = {name: value for name, value in vars(obj).items() if name in changes}
    try:
        for name, value in changes.items():
            setattr(obj, name, value)
        yield obj
    finally:
        for name in changes:
            if name in before:
                setattr(obj, name, before[name])
            elif name in vars(obj):
                delattr(obj, name)
