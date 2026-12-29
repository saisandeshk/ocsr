import random
from collections.abc import Callable
from typing import NamedTuple


def observe(target: Callable, data: bytes) -> tuple[frozenset[int], bool]:
    """The points that a run of the target has reached, and whether it crashed."""
    ...


def fuzz(
    target: Callable, seeds: list[bytes], budget: int, rng: random.Random
) -> "Found":
    """Looks for an input that crashes the target, in so many runs. Inputs that
    reach something new are kept, and new ones are made from those."""
    ...


# Ready to use:


class Found(NamedTuple):
    """What came out of it: the input that crashed, if there is one."""

    crash: bytes | None
    runs: int
    corpus: list[bytes]


def mutate(data: bytes, rng: random.Random) -> bytes:
    """The data with one byte replaced (half of the time), added or removed."""
    at = rng.randrange(len(data) + 1)
    what = rng.randrange(4)
    if what == 3:
        return data[:at] + data[at + 1 :]
    return data[:at] + bytes([rng.randrange(256)]) + data[at + (what < 2) :]


def read_picture(data: bytes, reach: Callable[[int], None]) -> int | None:
    """The last pixel of a picture: "PIC!", width, height, and the pixels."""
    reach(0)
    for i, letter in enumerate(b"PIC!"):
        if i >= len(data) or data[i] != letter:
            return None
        reach(i + 1)
    if len(data) < 6:
        return None
    reach(5)
    width, height, pixels = data[4], data[5], data[6:]
    size = (width * height) % 256
    if len(pixels) < size or width == 0 or height == 0:
        return None
    reach(6)
    return pixels[width * height - 1]
