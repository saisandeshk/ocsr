import re

NUMBER = re.compile(r"[+-]?\d+(\.\d+)?")


def coerce(args: dict, schema: dict[str, str]) -> tuple[dict, list[str]]:
    """The arguments with the types that the schema asks for,
    and what was changed for it."""
    fixed, notes = {}, []
    for name, value in args.items():
        new = _read(value, schema[name]) if name in schema else value
        if new is None:
            raise ValueError(f"{name}: {value} is no {schema[name]}")
        if type(new) is not type(value):
            notes.append(f"{name}: {value!r} became {new!r}")
        fixed[name] = new
    return fixed, notes


def _read(value: object, kind: str) -> object | None:
    """The value as this type, or None if it cannot be read as one."""
    if kind == "list":
        return value if isinstance(value, list) else [value]
    if kind == "string":
        return (
            value
            if isinstance(value, str)
            else str(value)
            if type(value) is int
            else None
        )
    if kind == "boolean":
        return (
            {"true": True, "false": False}.get(value.lower())
            if isinstance(value, str)
            else value
            if type(value) is bool
            else None
        )
    if isinstance(value, str) and (m := NUMBER.fullmatch(value.strip())):
        value = float(value) if m[1] else int(value)
    if type(value) is float and kind == "integer":
        return int(value) if value.is_integer() else None
    return value if type(value) in (int, float) else None
