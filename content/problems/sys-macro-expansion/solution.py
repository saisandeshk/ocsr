import re

Macro = str | tuple[list[str], str]


def tokens(text: str) -> list[str]:
    """The words, numbers, strings and signs of a text in C, in their order."""
    return re.findall(r'"[^"]*"|\w+|\+\+|--|&&|\|\||[<>=!]=|[^\s\w]', text)


def arguments(left: list[str]) -> tuple[list[list[str]], list[str]]:
    """The arguments of a call, from its "(" on, and the tokens behind its ")"."""
    found, depth = [[]], 0
    for i, token in enumerate(left):
        depth += (token == "(") - (token == ")")
        if depth == 0:
            return found, left[i + 1 :]
        if depth == 1 and token == ",":
            found.append([])
        elif i:
            found[-1].append(token)
    raise ValueError("a bracket is not closed")


def expand(text: str, macros: dict[str, Macro]) -> str:
    """The text as the preprocessor hands it on, with one blank between two tokens."""

    def replace(left: list[str], busy: frozenset[str]) -> list[str]:
        out = []
        while left:
            name, *left = left
            macro = macros.get(name)
            if macro is None:
                out.append(name)
            elif name in busy:
                out.append(name + "\0")  # not a name of a macro any more
            elif isinstance(macro, str):
                out += replace(tokens(macro), busy | {name})
            elif left[:1] != ["("]:
                out.append(name)
            else:
                found, left = arguments(left)
                given = dict(zip(macro[0], (replace(f, busy) for f in found)))
                body = [t for word in tokens(macro[1]) for t in given.get(word, [word])]
                out += replace(body, busy | {name})
        return out

    return " ".join(replace(tokens(text), frozenset())).replace("\0", "")
