def writes(program: list[tuple], mode: str, size: int = 4096) -> list[str]:
    """
    program: steps ("print", text), ("flush",), ("fork", child), ("exit",), ("_exit",)
    mode: "none", "line" or "full"
    size: how many characters the buffer holds in the mode "full"
    returns: the text of each call of write, by all processes, in their order
    """
    ...
