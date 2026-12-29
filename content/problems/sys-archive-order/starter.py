Files = dict[str, list[tuple[str, set[str], set[str]]]]


def link(files: Files, line: list[str]) -> tuple[list[str], list[str]]:
    """
    files: for each file name its object files as (name, defines, needs), one for an
        object file and any number for an archive, whose name ends in ".a"
    line: the file names as they stand on the command line
    returns: the object files in the program, in the order in which they were taken, and
        the names that stay undefined, sorted
    """
    ...


def shortest(files: Files, objects: list[str], archives: list[str]) -> list[str] | None:
    """
    returns: the shortest list of archives, some perhaps more than once, for which
        link(files, objects + list) misses nothing, or None
    """
    ...
