import json


def parse_tool_call(text: str) -> tuple[str, dict]:
    """The name and the arguments of the first tool call in the text of a model.

    ValueError if there is none.
    """
    read = json.JSONDecoder().raw_decode
    at = text.find("{")
    while at >= 0:
        call = _call(read, text, at)
        if call:
            return call
        at = text.find("{", at + 1)
    raise ValueError("no tool call found: a JSON object with a name and arguments")


def _call(read, text: str, at: int) -> tuple[str, dict] | None:
    try:
        value, _ = read(text, at)
        name, arguments = value.get("name"), value.get("arguments")
        if isinstance(arguments, str):
            arguments = json.loads(arguments)
    except ValueError:
        return None
    return (
        (name, arguments)
        if isinstance(name, str) and isinstance(arguments, dict)
        else None
    )
