import struct


def pack(values: list[float]) -> str:
    """The code of a series, as a string of zeros and ones."""
    code, last, window = [], None, None
    for value in values:
        bits = f"{as_int(value):064b}"
        if last is None:
            code.append(bits)
        elif bits == last:
            code.append("0")
        else:
            x = f"{as_int(value) ^ int(last, 2):064b}"
            start, end = min(x.index("1"), 31), len(x.rstrip("0"))
            if window and window[0] <= start and end <= window[1]:
                code.append("10" + x[slice(*window)])
            else:
                window = start, end
                code.append(f"11{start:05b}{end - start - 1:06b}{x[start:end]}")
        last = bits
    return "".join(code)


def unpack(bits: str, count: int) -> list[float]:
    """The series of `count` floats that belongs to the code."""
    place = 0

    def take(n: int) -> int:
        nonlocal place
        place += n
        return int(bits[place - n : place], 2)

    numbers, start, end = [], 0, 0
    for i in range(count):
        if i == 0:
            numbers.append(take(64))
        elif take(1) == 0:
            numbers.append(numbers[-1])
        else:
            if take(1):
                start = take(5)
                end = start + take(6) + 1
            numbers.append(numbers[-1] ^ take(end - start) << 64 - end)
    return [as_float(n) for n in numbers]


# Ready to use:


def as_int(value: float) -> int:
    """The integer with the same 64 bits as the float."""
    return struct.unpack(">Q", struct.pack(">d", value))[0]


def as_float(number: int) -> float:
    """The float with the same 64 bits as the integer."""
    return struct.unpack(">d", struct.pack(">Q", number))[0]
