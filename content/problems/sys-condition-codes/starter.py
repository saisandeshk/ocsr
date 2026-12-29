def flags(operation: str, a: int, b: int, w: int = 64) -> tuple[int, dict[str, int]]:
    """The lowest w bits of a + b ("add"), a - b ("sub") or a & b ("and"), and the
    four condition codes CF, ZF, SF and OF. a and b are patterns of w bits."""
    ...


def taken(jump: str, codes: dict[str, int]) -> bool:
    """Whether this conditional jump is taken with these condition codes."""
    ...
