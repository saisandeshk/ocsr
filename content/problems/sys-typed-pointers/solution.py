Kind = str | tuple

SIZE = {"char": 1, "int": 4, "long": 8}


def size_of(kind: Kind) -> int:
    """How many bytes something of this type has."""
    match kind:
        case ("array", n, element):
            return n * size_of(element)
        case ("pointer", _):
            return 8
    return SIZE[kind]


def move(address: int, kind: Kind, i: int) -> int:
    """The address i elements behind this one, if elements of this type lie there."""
    return address + i * size_of(kind)


def locate(
    memory: bytes, address: int, kind: Kind, indices: list[int]
) -> tuple[int, Kind, list[int]]:
    """Where x[i][j]... lies for a variable x of this type at this address, which type
    it has, and at which addresses a pointer was read on the way."""
    reads = []
    for i in indices:
        match kind:
            case ("array", _, element):
                start = address
            case ("pointer", element):
                reads.append(address)
                start = int.from_bytes(memory[address : address + 8], "little")
            case _:
                raise TypeError(f"{kind} has no elements")
        address, kind = move(start, element, i), element
    return address, kind, reads
