Pass = tuple[str, int]


def schedule(stages: int, micro: int) -> list[list[Pass]]:
    """The passes of each stage in order: ("F", i) and ("B", i)
    for the micro-batch i."""
    ...


def most_kept(passes: list[Pass]) -> int:
    """The largest number of micro-batches whose activations are in memory
    at the same time."""
    ...
