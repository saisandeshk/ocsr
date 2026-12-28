from itertools import groupby


def sanitize_tool_output(output: str, forbidden_patterns: list[str]) -> str:
    """The text with every occurrence of a forbidden text blacked out,
    overlapping ones included."""
    ...
