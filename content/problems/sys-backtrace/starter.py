def where(address: int, symbols: dict[str, int]) -> tuple[str, int]:
    """The function in whose code an address lies, and how far behind its beginning."""
    ...


def backtrace(
    memory: dict[int, int], rip: int, rbp: int, symbols: dict[str, int]
) -> list[tuple[str, int]]:
    """The functions that are active, from the innermost to the outermost, each with
    the place in its code at which it is or goes on."""
    ...
