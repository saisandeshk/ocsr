from typing import NamedTuple


class Section(NamedTuple):
    data: bytes
    symbols: dict[str, int]
    holes: list[tuple[int, str, str, int]]


def place(sections: list[Section], base: int) -> tuple[list[int], dict[str, int]]:
    """
    base: the address of the first section, a multiple of 16
    returns: the address of each section, and the address of each name
    """
    ...


def link(
    sections: list[Section], base: int, others: dict[str, int] | None = None
) -> bytes:
    """
    others: addresses of names that are defined outside of the sections
    returns: the bytes from base to the end of the last section, with all holes filled
    """
    ...


# Ready to use:


def run(image: bytes, base: int, start: int) -> int:
    """
    Calls the function at the address start and returns %eax. It knows call, ret, loads
    of %edi and %eax, an addition from memory, one lea, and changes of %rsp.
    """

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
