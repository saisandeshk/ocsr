Edge = tuple[int, int, int, int]


def prices(n: int, edges: list[Edge], flow: list[int]) -> list[int] | None:
    """
    edges: (u, v, capacity, cost) for each edge
    flow: how many units go over each edge
    returns: for each node the cheapest way to it from anywhere in the residual graph,
        0 or less, or None if there is a circle with a negative cost
    """
    ...


def cheapest(
    n: int, edges: list[Edge], source: int, sink: int, amount: int
) -> list[int] | None:
    """returns: how many units go over each edge, or None if they do not fit"""
    ...


def assign(costs: list[list[int]]) -> list[int]:
    """
    costs: shape (n, n), what each worker asks for each job
    returns: the job of each worker, for the smallest total
    """
    ...
