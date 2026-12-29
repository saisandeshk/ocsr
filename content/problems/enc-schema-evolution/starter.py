from collections.abc import Collection

Schema = dict[int, tuple[str, str, object]]


def write(schema: Schema, record: dict) -> dict[int, object]:
    """The message of a record: from numbers to values, without defaults."""
    ...


def read(schema: Schema, message: dict[int, object]) -> dict:
    """The record of a message, with all names, and unknown fields under "?"."""
    ...


def breaks(old: Schema, new: Schema, reserved: Collection[int] = ()) -> list[int]:
    """The numbers at which old and new programs would misunderstand each other."""
    ...
