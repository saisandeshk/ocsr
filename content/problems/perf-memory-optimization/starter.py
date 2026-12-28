def plan(tensors: list[tuple[str, int, int, int]]) -> tuple[dict[str, int], int]:
    """A first byte for each tensor (name, size, first line, last line),
    and how large the block has to be."""
    ...


def most_alive(tensors: list[tuple[str, int, int, int]]) -> int:
    """The most bytes that are needed at one time. No plan can do with less."""
    ...
