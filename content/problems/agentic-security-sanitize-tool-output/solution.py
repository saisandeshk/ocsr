from itertools import groupby


def sanitize_tool_output(output: str, forbidden_patterns: list[str]) -> str:
    """The text with every occurrence of a forbidden text blacked out,
    overlapping ones included."""
    secret = [False] * len(output)
    for pattern in filter(None, forbidden_patterns):
        start = output.find(pattern)
        while start >= 0:
            secret[start : start + len(pattern)] = [True] * len(pattern)
            start = output.find(pattern, start + 1)
    pieces = []
    for hidden, stretch in groupby(zip(secret, output), key=lambda pair: pair[0]):
        pieces.append("[REDACTED]" if hidden else "".join(char for _, char in stretch))
    return "".join(pieces)
