def truncate_at_stop(text: str, stops: list[str]) -> tuple[str, bool]:
    """The text before the stop that begins first, and True.

    Without any stop, the whole text and False.
    """
    ...


def safe_emit_length(buffer: str, stops: list[str]) -> int:
    """How many characters from the front can be sent,
    when the end may be the beginning of a stop."""
    ...
