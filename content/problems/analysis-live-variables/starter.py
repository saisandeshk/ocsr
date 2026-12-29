Instruction = tuple[str | None, tuple[str, ...], tuple[int, ...]]


def live_after(program: list[Instruction]) -> list[set[str]]:
    """For each instruction, the variables whose value may still be read after it."""
    ...


def removable(program: list[Instruction]) -> list[int]:
    """The numbers of all instructions that can go because nobody reads their value,
    in rising order."""
    ...
