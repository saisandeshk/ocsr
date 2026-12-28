import json


def parse_tool_call(text: str) -> tuple[str, dict]:
    """The name and the arguments of the first tool call in the text of a model.

    ValueError if there is none.
    """
    ...
