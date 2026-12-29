import re

Tree = int | str | tuple


def parse(text: str) -> Tree:
    """The tree of an expression in C: a number, a name, (operator, tree)
    or (operator, left, right)."""
    ...


def brackets(tree: Tree) -> str:
    """The expression with a pair of brackets around every operation."""
    ...


def value(tree: Tree, names: dict[str, int]) -> int:
    """What C computes for this tree, with these values of the names."""
    ...


# Ready to use:

LEVEL = {
    **{"*": 10, "/": 10, "%": 10, "+": 9, "-": 9, "<<": 8, ">>": 8},
    **{"<": 7, "<=": 7, ">": 7, ">=": 7, "==": 6, "!=": 6},
    **{"&": 5, "^": 4, "|": 3, "&&": 2, "||": 1},
}


def tokens(text: str) -> list[str]:
    """The numbers, names, operators and brackets of an expression, in their order."""
    return re.findall(r"\w+|<<|>>|[<>=!]=|&&|\|\||[-+*/%<>&^|!~()]", text)
