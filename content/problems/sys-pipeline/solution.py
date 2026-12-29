class File:
    def __init__(self, name: str) -> None:
        self.name = name
        self.refs = 0


class Table:
    def __init__(self, limit: int = 1024) -> None:
        self.files: dict[int, File] = {}
        self.limit = limit

    def open(self, file: File) -> int:
        fd = next((i for i in range(self.limit) if i not in self.files), None)
        if fd is None:
            raise OSError("too many open files")
        self.files[fd] = file
        file.refs += 1
        return fd

    def close(self, fd: int) -> None:
        if fd not in self.files:
            raise OSError("bad file descriptor")
        self.files.pop(fd).refs -= 1

    def dup2(self, old: int, new: int) -> None:
        if old not in self.files:
            raise OSError("bad file descriptor")
        if old == new:
            return
        if new in self.files:
            self.close(new)
        self.files[new] = self.files[old]
        self.files[new].refs += 1

    def fork(self) -> "Table":
        child = Table(self.limit)
        child.files = dict(self.files)
        for file in child.files.values():
            file.refs += 1
        return child


def pipeline(shell: Table, n: int) -> list[Table]:
    programs, source = [], None
    for i in range(n):
        ends = [shell.open(end) for end in pipe(i)] if i + 1 < n else []
        program = shell.fork()
        if source is not None:
            program.dup2(source, 0)
            program.close(source)
            shell.close(source)
        if ends:
            source, sink = ends
            program.dup2(sink, 1)
            program.close(source)
            program.close(sink)
            shell.close(sink)
        programs.append(program)
    return programs


def pipe(i: int) -> tuple[File, File]:
    return File(f"pipe {i} read"), File(f"pipe {i} write")
