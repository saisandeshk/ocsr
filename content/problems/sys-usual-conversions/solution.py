Typed = tuple[int, str]

WIDTH = {"char": 8, "short": 16, "int": 32, "long": 64}


def shape(kind: str) -> tuple[int, bool]:
    """The width of a type in bits, and whether it is unsigned."""
    return WIDTH[kind.removeprefix("unsigned ")], kind.startswith("unsigned")


def convert(value: int, kind: str) -> int:
    """What a whole number becomes when it is stored in a variable of this type."""
    bits, unsigned = shape(kind)
    value %= 1 << bits
    if not unsigned and value >> bits - 1:
        value -= 1 << bits
    return value


def common(a: str, b: str) -> str:
    """The type in which C computes with operands of these two types."""
    a, b = ("int" if shape(kind)[0] < 32 else kind for kind in (a, b))
    return max(a, b, key=shape)


def apply(sign: str, left: Typed, right: Typed) -> Typed:
    """The value and the type of `left sign right`, for one of + - * / < > ==."""
    kind = common(left[1], right[1])
    a, b = convert(left[0], kind), convert(right[0], kind)
    match sign:
        case "<":
            return int(a < b), "int"
        case ">":
            return int(a > b), "int"
        case "==":
            return int(a == b), "int"
        case "+":
            exact = a + b
        case "-":
            exact = a - b
        case "*":
            exact = a * b
        case "/":
            exact = abs(a) // abs(b)
            if (a < 0) != (b < 0):
                exact = -exact
    value = convert(exact, kind)
    if value != exact and not shape(kind)[1]:
        raise OverflowError(f"{a} {sign} {b} does not fit into {kind}")
    return value, kind
