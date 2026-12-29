import operator

DO = {"add": operator.add, "sub": operator.sub, "and": operator.and_}


def flags(operation: str, a: int, b: int, w: int = 64) -> tuple[int, dict[str, int]]:
    """The lowest w bits of a + b ("add"), a - b ("sub") or a & b ("and"), and the
    four condition codes CF, ZF, SF and OF. a and b are patterns of w bits."""
    half, full = 1 << w - 1, 1 << w

    def signed(x: int) -> int:
        return x - full if x >= half else x

    unsigned = DO[operation](a, b)
    exact = DO[operation](signed(a), signed(b))
    result = unsigned % full
    return result, {
        "CF": int(not 0 <= unsigned < full),
        "ZF": int(result == 0),
        "SF": int(result >= half),
        "OF": int(not -half <= exact < half),
    }


def taken(jump: str, codes: dict[str, int]) -> bool:
    """Whether this conditional jump is taken with these condition codes."""
    CF, ZF, SF, OF = (bool(codes[name]) for name in ("CF", "ZF", "SF", "OF"))
    less = SF != OF
    match jump:
        case "je":
            return ZF
        case "jl":
            return less
        case "jle":
            return less or ZF
        case "jb":
            return CF
        case "jbe":
            return CF or ZF
        case "js":
            return SF
    opposite = {"jne": "je", "jge": "jl", "jg": "jle"}
    opposite |= {"jae": "jb", "ja": "jbe", "jns": "js"}
    if jump not in opposite:
        raise ValueError(f"no jump is called {jump}")
    return not taken(opposite[jump], codes)
