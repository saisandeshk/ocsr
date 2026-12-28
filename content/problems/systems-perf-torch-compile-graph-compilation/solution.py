from itertools import groupby


def graphs(program: list[tuple[str, str]]) -> list[list[tuple[str, str]]]:
    """The program, cut at the lines of the kind "python", which are left out.

    No graph is empty.
    """
    return [
        list(lines)
        for broken, lines in groupby(program, key=lambda line: line[1] == "python")
        if not broken
    ]


def kernels(program: list[tuple[str, str]]) -> list[list[str]]:
    """The kernels in the order in which they run,
    each as the names of its operations."""
    out: list[list[str]] = []
    for graph in graphs(program):
        before = None
        for name, kind in graph:
            if kind == before == "elementwise":
                out[-1].append(name)
            else:
                out.append([name])
            before = kind
    return out
