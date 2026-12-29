class Kernel:
    """The table of processes, with the numbers 1 to limit."""

    def __init__(self, limit: int) -> None:
        ...

    def fork(self, parent: int) -> int:
        """returns: the number of the new child, or -1 if no number is free"""
        ...

    def exit(self, pid: int, code: int) -> None:
        """the process ends by itself"""
        ...

    def kill(self, pid: int, signal: int) -> None:
        """the process is ended by a signal, if it is still running"""
        ...

    def wait(self, pid: int) -> tuple[int, int] | None:
        """returns: (child, status) of a child that has ended, or None if all run"""
        ...

    def zombies(self) -> list[int]:
        """returns: the numbers of all that have ended and are not collected"""
        ...
