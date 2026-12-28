import numpy as np


class ByteCache:
    """One vector for each token and each head, in 8 bits,
    with a scale for each vector."""

    def __init__(self, length: int, heads: int, size: int):
        self.numbers = np.zeros((heads, length, size), dtype=np.int8)
        self.scales = np.zeros((heads, length), dtype=np.float32)
        self.tokens = 0

    @property
    def nbytes(self) -> int:
        """The bytes that are reserved, for the numbers and the scales."""
        return self.numbers.nbytes + self.scales.nbytes

    def append(self, v: np.ndarray) -> None:
        """Stores the vectors of the next token, (heads, size).

        IndexError if there is no room.
        """
        t = self.tokens
        if t == self.scales.shape[1]:
            raise IndexError(f"the cache has room for {t} tokens")
        scale = np.abs(v).max(axis=1) / 127
        self.numbers[:, t] = np.rint(v / np.where(scale > 0, scale, 1.0)[:, None])
        self.scales[:, t] = scale
        self.tokens = t + 1

    def read(self) -> np.ndarray:
        """The approximate vectors of all tokens so far,
        float32, (heads, tokens, size)."""
        t = self.tokens
        return self.numbers[:, :t].astype(np.float32) * self.scales[:, :t, None]
