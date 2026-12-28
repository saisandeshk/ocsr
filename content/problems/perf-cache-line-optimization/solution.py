def layout(fields: list[tuple[str, int]]) -> tuple[dict[str, int], int]:
    """The first byte of each field, and the size of the struct with all gaps."""
    at, places = 0, {}
    for name, size in fields:
        at += -at % size
        places[name] = at
        at += size
    return places, at + -at % max(size for _, size in fields)


def tight(fields: list[tuple[str, int]]) -> list[tuple[str, int]]:
    """The fields in an order that needs the least memory."""
    return sorted(fields, key=lambda field: -field[1])


def lines_read(n: int, size: int, at: int, line: int = 64) -> int:
    """How many lines of the cache hold the field at byte `at` in n structs that stand
    one after the other."""
    return len({(i * size + at) // line for i in range(n)})
