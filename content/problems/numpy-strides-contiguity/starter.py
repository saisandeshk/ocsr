def strides_for(
    shape: tuple[int, ...], itemsize: int, order: str = "C"
) -> tuple[int, ...]:
    """How many bytes one step along each axis is,
    for a new array in C or Fortran order."""
    ...


def offset_of(index: tuple[int, ...], strides: tuple[int, ...]) -> int:
    """How many bytes from the start the element with this index stands."""
    ...


def is_contiguous(
    shape: tuple[int, ...], strides: tuple[int, ...], itemsize: int
) -> bool:
    """Whether the elements lie side by side in C order, without a gap."""
    ...
