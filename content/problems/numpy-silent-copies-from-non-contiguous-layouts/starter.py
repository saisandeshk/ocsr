import math


def collapse(shape: tuple, strides: tuple) -> tuple[tuple, tuple]:
    """The same memory with as few axes as possible:
    neighbors that lie one behind the other are joined."""
    ...


def view_strides(shape: tuple, strides: tuple, new_shape: tuple) -> tuple | None:
    """The strides with which the same memory has the new shape,
    or None if only a copy can have it."""
    ...
