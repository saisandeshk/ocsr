def step(memory: list[int], registers: list[int], pc: int) -> int | None:
    """Runs the instruction at address pc, and changes the memory of 256 bytes
    and the 4 registers. Returns the address of the next one, or None at a stop."""
    kind, r = divmod(memory[pc], 16)
    r %= 4
    b = memory[(pc + 1) % 256]
    behind = (pc + (1 if kind == 5 else 2)) % 256
    match kind:
        case 0:
            return None
        case 1:
            registers[r] = b
        case 2:
            registers[r] = memory[b]
        case 3:
            memory[b] = registers[r]
        case 4:
            registers[r] = (registers[r] + registers[b % 4]) % 256
        case 5:
            registers[r] = (registers[r] - 1) % 256
        case 6:
            return b if registers[r] else behind
        case _:
            raise ValueError(f"no instruction {memory[pc]:#04x} at address {pc}")
    return behind


def run(
    program: list[int] | bytes, limit: int = 10_000
) -> tuple[list[int], list[int]]:
    """The registers and the memory after the program, which lies at address 0."""
    memory = [*program, *[0] * (256 - len(program))]
    registers, pc = [0] * 4, 0
    for _ in range(limit):
        pc = step(memory, registers, pc)
        if pc is None:
            return registers, memory
    raise TimeoutError(f"still running after {limit} instructions")
