def strides_for(
    shape: tuple[int, ...], itemsize: int, order: str = "C"
) -> tuple[int, ...]:
    """How many bytes one step along each axis is,
    for a new array in C or Fortran order."""
    if order == "F":
        return strides_for(shape[::-1], itemsize)[::-1]
    strides, step = [], itemsize
    for length in reversed(shape):
        strides.append(step)
        step *= length
    return tuple(reversed(strides))


def offset_of(index: tuple[int, ...], strides: tuple[int, ...]) -> int:
    """How many bytes from the start the element with this index stands."""
    return sum(i * s for i, s in zip(index, strides, strict=True))


def is_contiguous(
    shape: tuple[int, ...], strides: tuple[int, ...], itemsize: int
) -> bool:
    """Whether the elements lie side by side in C order, without a gap."""
    if 0 in shape:
        return True
    want = itemsize
    for length, stride in zip(reversed(shape), reversed(strides)):
        if length != 1:
            if stride != want:
                return False
            want *= length
    return True
