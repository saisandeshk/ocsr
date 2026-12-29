from typing import NamedTuple


class Section(NamedTuple):
    data: bytes
    symbols: dict[str, int]
    holes: list[tuple[int, str, str, int]]


def place(sections: list[Section], base: int) -> tuple[list[int], dict[str, int]]:
    starts, symbols, address = [], {}, base
    for section in sections:
        address = (address + 15) // 16 * 16
        starts.append(address)
        for name, offset in section.symbols.items():
            symbols[name] = address + offset
        address += len(section.data)
    return starts, symbols


def link(
    sections: list[Section], base: int, others: dict[str, int] | None = None
) -> bytes:
    starts, symbols = place(sections, base)
    symbols = (others or {}) | symbols
    image = bytearray()
    for start, section in zip(starts, sections):
        image += bytes(start - base - len(image)) + section.data
        for offset, kind, name, addend in section.holes:
            value, size = symbols[name] + addend, 8 if kind == "64" else 4
            relative = kind == "PC32"
            if relative:
                value -= start + offset
            at = start - base + offset
            image[at : at + size] = value.to_bytes(size, "little", signed=relative)
    return bytes(image)


def run(image: bytes, base: int, start: int) -> int:
    def word(address: int) -> int:
        at = address - base
        return int.from_bytes(image[at : at + 4], "little", signed=True)

    eax, edi, ip, stack = 0, 0, start, []
    while True:
        code = image[ip - base : ip - base + 3].hex()
        if code.startswith("c3"):
            if not stack:
                return eax
            ip = stack.pop()
        elif code.startswith("e8"):
            stack.append(ip + 5)
            ip += 5 + word(ip + 1)
        elif code.startswith("4883"):
            ip += 4
        elif code == "8d0478":
            ip, eax = ip + 3, eax + 2 * edi
        elif code[:4] in ("8b3d", "8b05", "0305"):
            ip += 6
            value = word(ip + word(ip - 4))
            if code.startswith("8b3d"):
                edi = value
            else:
                eax = value + (eax if code.startswith("03") else 0)
        else:
            raise ValueError(f"no instruction at {ip:#x}")
