def layout(fields: list[tuple[str, int]]) -> tuple[dict[str, int], int]:
    """The first byte of each field, and the size of the struct with all gaps."""
    ...


def tight(fields: list[tuple[str, int]]) -> list[tuple[str, int]]:
    """The fields in an order that needs the least memory."""
    ...


def lines_read(n: int, size: int, at: int, line: int = 64) -> int:
    """How many lines of the cache hold the field at byte `at` in n structs that stand
    one after the other."""
    ...
