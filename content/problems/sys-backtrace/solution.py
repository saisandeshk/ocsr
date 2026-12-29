def where(address: int, symbols: dict[str, int]) -> tuple[str, int]:
    """The function in whose code an address lies, and how far behind its beginning."""
    before = [(start, name) for name, start in symbols.items() if start <= address]
    start, name = max(before, default=(0, "?"))
    return name, address - start


def backtrace(
    memory: dict[int, int], rip: int, rbp: int, symbols: dict[str, int]
) -> list[tuple[str, int]]:
    """The functions that are active, from the innermost to the outermost, each with
    the place in its code at which it is or goes on."""
    found = [where(rip, symbols)]
    while memory.get(rbp) and rbp + 8 in memory:
        # One byte before the return address lies the call.
        name, behind = where(memory[rbp + 8] - 1, symbols)
        found.append((name, behind + 1))
        if memory[rbp] <= rbp:
            break
        rbp = memory[rbp]
    return found
