from contextlib import AbstractContextManager
from typing import Any


def temporarily(obj: Any, **changes: Any) -> AbstractContextManager[Any]:
    """For the length of a with block, the attributes of obj have these values.

    Afterwards all is as it was.
    """
    ...
