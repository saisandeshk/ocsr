import struct


def pack(values: list[float]) -> str:
    """The code of a series, as a string of zeros and ones."""
    ...


def unpack(bits: str, count: int) -> list[float]:
    """The series of `count` floats that belongs to the code."""
    ...


# Ready to use:


def as_int(value: float) -> int:
    """The integer with the same 64 bits as the float."""
    return struct.unpack(">Q", struct.pack(">d", value))[0]


def as_float(number: int) -> float:
    """The float with the same 64 bits as the integer."""
    return struct.unpack(">d", struct.pack(">Q", number))[0]
