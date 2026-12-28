def graphs(program: list[tuple[str, str]]) -> list[list[tuple[str, str]]]:
    """The program, cut at the lines of the kind "python", which are left out.

    No graph is empty.
    """
    ...


def kernels(program: list[tuple[str, str]]) -> list[list[str]]:
    """The kernels in the order in which they run,
    each as the names of its operations."""
    ...
