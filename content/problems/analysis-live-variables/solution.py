Instruction = tuple[str | None, tuple[str, ...], tuple[int, ...]]


def live_after(program: list[Instruction]) -> list[set[str]]:
    """For each instruction, the variables whose value may still be read after it."""
    before = [set() for _ in program]
    after = [set() for _ in program]
    changed = True
    while changed:
        changed = False
        for i in reversed(range(len(program))):
            target, reads, following = program[i]
            after[i] = set().union(*(before[j] for j in following))
            new = (after[i] - {target}) | set(reads)
            if new != before[i]:
                before[i] = new
                changed = True
    return after


def removable(program: list[Instruction]) -> list[int]:
    """The numbers of all instructions that can go because nobody reads their value,
    in rising order."""
    program = list(program)
    gone = []
    while True:
        after = live_after(program)
        found = [
            i
            for i, (target, _, _) in enumerate(program)
            if target is not None and target not in after[i]
        ]
        if not found:
            return sorted(gone)
        gone += found
        for i in found:
            program[i] = (None, (), program[i][2])
