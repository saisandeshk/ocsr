from typing import Any


def apply(settings: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
    """The settings with the changes of the patch: None removes a key,
    a dictionary is applied one level deeper."""
    ...


def difference(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    """The smallest patch that makes `after` out of `before`."""
    ...
