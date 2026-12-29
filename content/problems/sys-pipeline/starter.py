class File:
    """An open file, and how many descriptors stand for it."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.refs = 0


class Table:
    """The descriptors of one process."""

    def __init__(self, limit: int = 1024) -> None:
        self.files: dict[int, File] = {}
        self.limit = limit

    def open(self, file: File) -> int:
        """returns: the lowest number that was free, which stands for the file now"""
        ...

    def close(self, fd: int) -> None:
        ...

    def dup2(self, old: int, new: int) -> None:
        ...

    def fork(self) -> "Table":
        """returns: the table of a new child"""
        ...


def pipeline(shell: Table, n: int) -> list[Table]:
    """returns: the tables of n programs, each connected with the next one by a pipe"""
    ...


# Ready to use:


def pipe(i: int) -> tuple[File, File]:
    """returns: the read end and the write end of pipe number i"""
    return File(f"pipe {i} read"), File(f"pipe {i} write")
