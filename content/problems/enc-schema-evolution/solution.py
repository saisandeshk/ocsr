from collections.abc import Collection

Schema = dict[int, tuple[str, str, object]]


def write(schema: Schema, record: dict) -> dict[int, object]:
    """The message of a record: from numbers to values, without defaults."""
    numbers = {name: number for number, (name, _, _) in schema.items()}
    message = dict(record.get("?", {}))
    for name, value in record.items():
        if name != "?" and value != schema[numbers[name]][2]:
            message[numbers[name]] = value
    return message


def read(schema: Schema, message: dict[int, object]) -> dict:
    """The record of a message, with all names, and unknown fields under "?"."""
    record = {name: message.get(n, default) for n, (name, _, default) in schema.items()}
    unknown = {n: value for n, value in message.items() if n not in schema}
    return record | {"?": unknown} if unknown else record


def breaks(old: Schema, new: Schema, reserved: Collection[int] = ()) -> list[int]:
    """The numbers at which old and new programs would misunderstand each other."""
    names = {name for name, _, _ in old.values()}
    bad = {n for n in old if n not in new and n not in reserved}
    for n, (name, kind, _) in new.items():
        if n in old:
            wrong = old[n][1] != kind
        else:
            wrong = n in reserved or name in names
        if wrong:
            bad.add(n)
    return sorted(bad)
