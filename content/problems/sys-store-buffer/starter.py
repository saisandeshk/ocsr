Thread = list[tuple]


def outcomes(threads: list[Thread], buffers: bool = True) -> set[tuple[int, ...]]:
    """
    threads: steps ("store", name, value), ("load", name) and ("fence",)
    returns: all possible results, each with the values of all loads, thread by thread
    """
    ...


def repair(threads: list[Thread]) -> list[tuple[int, int]]:
    """
    returns: the fewest places (thread, k) for a fence before step k of the thread, such
        that nothing can happen that could not happen without buffers
    """
    ...
