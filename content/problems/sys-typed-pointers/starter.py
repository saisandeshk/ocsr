Kind = str | tuple


def size_of(kind: Kind) -> int:
    """How many bytes something of this type has."""
    ...


def move(address: int, kind: Kind, i: int) -> int:
    """The address i elements behind this one, if elements of this type lie there."""
    ...


def locate(
    memory: bytes, address: int, kind: Kind, indices: list[int]
) -> tuple[int, Kind, list[int]]:
    """Where x[i][j]... lies for a variable x of this type at this address, which type
    it has, and at which addresses a pointer was read on the way."""
    ...
