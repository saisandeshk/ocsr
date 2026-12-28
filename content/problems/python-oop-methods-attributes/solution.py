from typing import Any


def where(obj: Any, name: str) -> tuple[str, Any]:
    """Where Python finds the attribute, "object" or the name of a class,
    and what stands there."""
    places = [("object", vars(obj))] + [
        (cls.__name__, vars(cls)) for cls in type(obj).__mro__
    ]
    for place, attributes in places:
        if name in attributes:
            return place, attributes[name]
    raise AttributeError(f"{type(obj).__name__!r} object has no attribute {name!r}")
