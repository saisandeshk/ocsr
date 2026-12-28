import numpy as np


class ShapeError(ValueError):
    """An array does not have the shape that was expected.

    Has .name, .expected and .got.
    """

    def __init__(self, name: str, expected: tuple, got: tuple[int, ...]):
        super().__init__(f"{name} should have the shape {expected} and has {got}")
        self.name, self.expected, self.got = name, expected, got


def check_shape(
    array: np.ndarray, expected: tuple[int | str | None, ...], name: str = "array"
) -> dict[str, int]:
    """Raises a ShapeError if the shape does not fit.
    Returns the length for each text in expected.

    expected: for each axis its length, or None for any,
    or a text that stands for the same length everywhere.
    """
    problem = ShapeError(name, expected, array.shape)
    if len(expected) != array.ndim:
        raise problem
    sizes: dict[str, int] = {}
    for want, length in zip(expected, array.shape):
        if isinstance(want, str):
            want = sizes.setdefault(want, length)
        if want is not None and want != length:
            raise problem
    return sizes
