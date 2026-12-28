from typing import Any


def names_of(obj: Any, namespace: dict[str, Any]) -> list[str]:
    """All names in the dict that are tied to exactly this object,
    in alphabetical order."""
    return sorted(name for name, value in namespace.items() if value is obj)
