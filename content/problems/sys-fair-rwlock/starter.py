class Lock:
    """Decides who may be inside: any number of readers, or one writer."""

    def __init__(self, policy: str) -> None:
        """policy: "readers" or "fair" """
        ...

    def arrive(self, who: int, kind: str) -> list[int]:
        """
        kind: "read" or "write"
        returns: the threads that enter now, in the order of their arrival
        """
        ...

    def leave(self, who: int) -> list[int]:
        """returns: the threads that enter now, in the order of their arrival"""
        ...


def waits(requests: list[tuple[int, str, int]], policy: str) -> list[int]:
    """
    requests: (time of arrival, kind, how long it stays inside) for each thread
    returns: how long each thread waits before it enters
    """
    ...
