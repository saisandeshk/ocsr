def add_fits(a: "Int", b: "Int") -> bool:
    """Whether a + b fits into an int. Nothing overflows on the way."""
    ...


def multiply_fits(a: "Int", b: "Int") -> bool:
    """Whether a * b fits into an int. Nothing overflows on the way."""
    ...


def read_int(text: str) -> "Int | None":
    """The number that a text stands for, or None if it does not fit into an int."""
    ...


# Ready to use:


class Undefined(Exception):
    """C says nothing about what happens here."""


class Int(int):
    """A signed whole number of 32 bits, with the arithmetic of C."""

    def __new__(cls, value: int) -> "Int":
        if not -(2**31) <= value < 2**31:
            raise Undefined(f"{value} does not fit")
        return super().__new__(cls, value)

    def __add__(self, other: int) -> "Int":
        return Int(int(self) + int(other))

    def __sub__(self, other: int) -> "Int":
        return Int(int(self) - int(other))

    def __rsub__(self, other: int) -> "Int":
        return Int(int(other) - int(self))

    def __mul__(self, other: int) -> "Int":
        return Int(int(self) * int(other))

    def __truediv__(self, other: int) -> "Int":
        if other == 0:
            raise Undefined("a division by 0")
        size = abs(int(self)) // abs(int(other))
        return Int(size if (self < 0) == (other < 0) else -size)

    def __neg__(self) -> "Int":
        return Int(-int(self))

    __radd__, __rmul__ = __add__, __mul__


LOW, HIGH = Int(-(2**31)), Int(2**31 - 1)
