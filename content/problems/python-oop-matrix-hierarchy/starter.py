from collections.abc import Sequence


class Matrix:
    """Something with a shape and entries that can be multiplied with a vector.

    This class is ready.
    """

    shape: tuple[int, int]

    def entry(self, i: int, j: int) -> float:
        """The number in row i and column j.

        Raises an IndexError if there is no such place.
        """
        raise NotImplementedError

    def times(self, vector: Sequence[float]) -> list[float]:
        """The product with a vector. Raises a ValueError if its length is wrong."""
        self.check(vector)
        rows, columns = self.shape
        return [
            sum(self.entry(i, j) * vector[j] for j in range(columns))
            for i in range(rows)
        ]

    def check_place(self, i: int, j: int) -> None:
        if not (0 <= i < self.shape[0] and 0 <= j < self.shape[1]):
            raise IndexError(
                f"there is no entry ({i}, {j}) in a matrix of the shape {self.shape}"
            )

    def check(self, vector: Sequence[float]) -> None:
        if len(vector) != self.shape[1]:
            raise ValueError(
                f"a matrix of shape {self.shape} and a vector of length {len(vector)}"
            )


class Dense(Matrix):
    """All numbers, as a list of rows."""

    def __init__(self, rows: list[list[float]]):
        ...


class Diagonal(Matrix):
    """Only the numbers on the diagonal. All others are 0."""

    def __init__(self, numbers: Sequence[float]):
        ...


class Product(Matrix):
    """left times right, without ever computing it."""

    def __init__(self, left: Matrix, right: Matrix):
        ...
