import re

Kind = str | tuple


def write(name: str, kind: Kind) -> str:
    """The declaration in C of a name with this type."""
    ...


def read(declaration: str) -> tuple[str, Kind]:
    """The name that is declared ("" if there is none), and its type."""
    ...


# Ready to use:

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
