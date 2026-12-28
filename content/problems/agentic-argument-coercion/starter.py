import re

NUMBER = re.compile(r"[+-]?\d+(\.\d+)?")


def coerce(args: dict, schema: dict[str, str]) -> tuple[dict, list[str]]:
    """The arguments with the types that the schema asks for,
    and what was changed for it."""
    ...
