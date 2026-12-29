import re
from collections.abc import Callable

Kind = str | tuple

WORDS = set("const void char short int long signed unsigned float double".split())


def tokens(text: str) -> list[str]:
    """The words, numbers, stars, brackets and commas, in their order."""
    return re.findall(r"\w+|[*(),\[\]]", text)


def say(kind: Kind) -> str:
    """The type in words."""
    match kind:
        case ("pointer", to):
            return f"pointer to {say(to)}"
        case ("array", n, of):
            return f"array of {n} {say(of)}"
        case ("function", takes, gives):
            return f"function ({', '.join(map(say, takes))}) returning {say(gives)}"
    return kind


def write(name: str, kind: Kind) -> str:
    """The declaration in C of a name with this type."""
    text = name
    while not isinstance(kind, str):
        if kind[0] == "pointer":
            text = "*" + text
        else:
            if text.startswith("*"):
                text = f"({text})"
            if kind[0] == "array":
                text += f"[{kind[1]}]"
            else:
                text += f"({', '.join(write('', k) for k in kind[1]) or 'void'})"
        kind = kind[-1]
    return f"{kind} {text}".rstrip()


def read(declaration: str) -> tuple[str, Kind]:
    """The name that is declared ("" if there is none), and its type."""
    left = tokens(declaration)[::-1]  # the next token is the last of the list

    def accept(token: str) -> bool:
        if left and left[-1] == token:
            left.pop()
            return True
        return False

    def whole() -> tuple[str, Kind]:
        words = []
        while left and left[-1] in WORDS:
            words.append(left.pop())
        name, wrap = declarator()
        return name, wrap(" ".join(words))

    def declarator() -> tuple[str, Callable[[Kind], Kind]]:
        """The name inside, and what becomes of the type that stands to its left."""
        stars = 0
        while accept("*"):
            stars += 1
        name, inner = "", lambda kind: kind
        if len(left) > 1 and left[-1] == "(" and left[-2] not in WORDS:
            left.pop()
            name, inner = declarator()
            left.pop()
        elif left and re.match(r"[A-Za-z_]", left[-1]):
            name = left.pop()
        behind = []
        while left and left[-1] in "[(":
            if accept("["):
                behind.append(("array", int(left.pop())))
                left.pop()
            else:
                behind.append(("function", parameters()))

        def wrap(kind: Kind) -> Kind:
            for _ in range(stars):
                kind = ("pointer", kind)
            for layer in reversed(behind):
                kind = (*layer, kind)
            return inner(kind)

        return name, wrap

    def parameters() -> list[Kind]:
        left.pop()
        kinds = [whole()[1]]
        while accept(","):
            kinds.append(whole()[1])
        left.pop()
        return [] if kinds == ["void"] else kinds

    return whole()
