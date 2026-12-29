def run(program: list[tuple], call: dict[str, int]) -> tuple[str, int]:
    """The verdict of a filter on a call, and how many instructions it took."""
    register = at = steps = 0
    while True:
        steps += 1
        match program[at]:
            case ("ret", verdict):
                return verdict, steps
            case ("load", field):
                register = call[field]
            case (kind, value, yes, no):
                holds = register == value if kind == "jeq" else register >= value
                at += yes if holds else no
        at += 1


def verify(program: list[tuple]) -> bool:
    """Whether the filter has only known instructions, stays inside itself
    and always ends with a verdict."""
    for at, instruction in enumerate(program):
        match instruction:
            case ("ret", str()) | ("load", "arch" | "nr"):
                pass
            case ("jeq" | "jge", int(), int(yes), int(no)):
                if min(yes, no) < 0 or at + 1 + max(yes, no) >= len(program):
                    return False
            case _:
                return False
    return bool(program) and program[-1][0] == "ret"


def build(verdicts: dict[int, str], default: str, arch: int) -> list[tuple]:
    """A filter that finds the verdict on a call number in few steps.
    Calls of another arch get "kill"."""

    def search(numbers: list[int]) -> list[tuple]:
        if not numbers:
            return [("ret", default)]
        if len(numbers) == 1:
            found = verdicts[numbers[0]]
            return [("jeq", numbers[0], 0, 1), ("ret", found), ("ret", default)]
        middle = len(numbers) // 2
        lower, upper = search(numbers[:middle]), search(numbers[middle:])
        return [("jge", numbers[middle], len(lower), 0), *lower, *upper]

    head = [("load", "arch"), ("jeq", arch, 1, 0), ("ret", "kill"), ("load", "nr")]
    return head + search(sorted(verdicts))
