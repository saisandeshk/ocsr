Symbol = tuple[str, str, int]
File = tuple[str, list[Symbol]]


def resolve(files: list[File]) -> tuple[dict[str, tuple[str, int]], list[str]]:
    """
    files: pairs (file, symbols), and each symbol is (name, letter of nm, size)
    returns: the winner of each name as {name: (file, size)}, and the errors
    """
    ...


def overruns(files: list[File]) -> list[tuple[str, str, int, int]]:
    """
    returns: (file, name, size in this file, size of the winner) for each common or weak
        variable that is larger in its file than the definition that won
    """
    ...
