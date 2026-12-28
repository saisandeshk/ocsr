import numpy as np


class ByteCache:
    """One vector for each token and each head, in 8 bits,
    with a scale for each vector."""

    def __init__(self, length: int, heads: int, size: int):
        ...

    @property
    def nbytes(self) -> int:
        """The bytes that are reserved, for the numbers and the scales."""
        ...

    def append(self, v: np.ndarray) -> None:
        """Stores the vectors of the next token, (heads, size).

        IndexError if there is no room.
        """
        ...

    def read(self) -> np.ndarray:
        """The approximate vectors of all tokens so far,
        float32, (heads, tokens, size)."""
        ...
