Instruction = tuple[str, str, tuple[str, ...]]
Times = tuple[int, int, int, int]


def producers(program: list[Instruction]) -> list[tuple[int | None, ...]]:
    """returns: for each register that is read, which instruction wrote it last"""
    ...


def limit(program: list[Instruction], latency: dict[str, int]) -> int:
    """returns: the cycles that the longest chain of dependent instructions takes"""
    ...


def simulate(
    program: list[Instruction], latency: dict[str, int], window: int, width: int
) -> list[Times]:
    """returns: the cycles in which each instruction enters, starts, is done, leaves"""
    ...
