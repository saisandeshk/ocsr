import re


def digits(value: int, base: int) -> str:
    """The digits of a whole number that is not negative, for a base from 2 to 16."""
    out = ""
    while value or not out:
        value, last = divmod(value, base)
        out = "0123456789abcdef"[last] + out
    return out


def format_c(layout: str, *args: int | str) -> str:
    """What printf in C prints for this layout. A number stands for its bits."""
    rest = iter(args)

    def show(found: re.Match) -> str:
        flags, width, precision, long, letter = found.groups()
        width = int(width or 0)
        if letter == "%":
            return "%"
        sign, zeros = "", False
        if letter == "s":
            body = next(rest)[: int(precision) if precision else None]
        elif letter == "c":
            body = chr(next(rest) & 0xFF)
        else:
            size = 64 if long else 32
            value = next(rest) & (1 << size) - 1
            if letter == "d" and value >> size - 1:
                value, sign = (1 << size) - value, "-"
            elif letter == "d" and "+" in flags:
                sign = "+"
            body = digits(value, 16 if letter == "x" else 10)
            zeros = "0" in flags and "-" not in flags
        if zeros:
            return sign + body.rjust(width - len(sign), "0")
        body = sign + body
        return body.ljust(width) if "-" in flags else body.rjust(width)

    return re.sub(r"%([-0+]*)(\d*)(?:\.(\d+))?(l?)([duxcs%])", show, layout)
