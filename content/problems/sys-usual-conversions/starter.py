Typed = tuple[int, str]


def convert(value: int, kind: str) -> int:
    """What a whole number becomes when it is stored in a variable of this type."""
    ...


def common(a: str, b: str) -> str:
    """The type in which C computes with operands of these two types."""
    ...


def apply(sign: str, left: Typed, right: Typed) -> Typed:
    """The value and the type of `left sign right`, for one of + - * / < > ==."""
    ...


# Ready to use:

WIDTH = {"char": 8, "short": 16, "int": 32, "long": 64}
