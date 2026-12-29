def step(memory: list[int], registers: list[int], pc: int) -> int | None:
    """Runs the instruction at address pc, and changes the memory of 256 bytes
    and the 4 registers. Returns the address of the next one, or None at a stop."""
    ...


def run(
    program: list[int] | bytes, limit: int = 10_000
) -> tuple[list[int], list[int]]:
    """The registers and the memory after the program, which lies at address 0."""
    ...
