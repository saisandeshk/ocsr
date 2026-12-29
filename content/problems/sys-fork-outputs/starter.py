def processes(program: list[tuple]) -> int:
    """
    program: steps ("print", text), ("fork", child), ("wait",) and ("exit",)
    returns: how many processes there are in total
    """
    ...


def outputs(program: list[tuple]) -> set[str]:
    """returns: all texts that the program can print, over all possible orders"""
    ...
