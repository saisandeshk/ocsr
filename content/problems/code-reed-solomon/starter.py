from _load import load_solution


def multiply(a: int, b: int) -> int:
    """returns: the product of two bytes in the field with 256 elements"""
    ...


def solve(A: list[list[int]], b: list[int]) -> list[int] | None:
    """
    A: m rows of n bytes each. b: m bytes
    returns: n bytes x with A x = b in the field, or None if there are none
    """
    ...


def correct(word: bytes, k: int) -> bytes:
    """
    word: n bytes, at most (n - k) // 2 of them wrong
    returns: the k bytes of the text
    """
    ...


# Ready to use:


def encode(text: bytes, extra: int) -> bytes:
    """returns: the text and extra more bytes, all of them values of one polynomial"""
    n = len(text) + extra
    return b"".join(load_solution("case-erasure").encode(text, len(text), n))


def rebuild(known: dict[int, int], k: int) -> bytes:
    """returns: the k bytes of the text, from the bytes at any k places or more"""
    pieces = {place: bytes([value]) for place, value in known.items()}
    return load_solution("case-erasure").decode(pieces, k, k)
