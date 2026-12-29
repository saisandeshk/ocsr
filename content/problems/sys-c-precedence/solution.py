import operator
import re

Tree = int | str | tuple

LEVEL = {
    **{"*": 10, "/": 10, "%": 10, "+": 9, "-": 9, "<<": 8, ">>": 8},
    **{"<": 7, "<=": 7, ">": 7, ">=": 7, "==": 6, "!=": 6},
    **{"&": 5, "^": 4, "|": 3, "&&": 2, "||": 1},
}


def tokens(text: str) -> list[str]:
    """The numbers, names, operators and brackets of an expression, in their order."""
    return re.findall(r"\w+|<<|>>|[<>=!]=|&&|\|\||[-+*/%<>&^|!~()]", text)


def parse(text: str) -> Tree:
    """The tree of an expression in C: a number, a name, (operator, tree)
    or (operator, left, right)."""
    left = tokens(text)[::-1]  # the next one is the last of the list

    def operand() -> Tree:
        token = left.pop()
        if token == "(":
            inner = expression(1)
            left.pop()
            return inner
        if token in "-!~":
            return token, operand()
        return int(token) if token.isdigit() else token

    def expression(least: int) -> Tree:
        tree = operand()
        while left and LEVEL.get(left[-1], 0) >= least:
            sign = left.pop()
            tree = sign, tree, expression(LEVEL[sign] + 1)
        return tree

    return expression(1)


def brackets(tree: Tree) -> str:
    """The expression with a pair of brackets around every operation."""
    match tree:
        case (sign, only):
            return f"({sign}{brackets(only)})"
        case (sign, left, right):
            return f"({brackets(left)} {sign} {brackets(right)})"
    return str(tree)


def divide(a: int, b: int) -> int:
    """The quotient, cut off toward zero."""
    size = abs(a) // abs(b)
    return size if (a < 0) == (b < 0) else -size


ONE = {"-": operator.neg, "~": operator.invert, "!": operator.not_}
TWO = {
    **{"*": operator.mul, "/": divide, "%": lambda a, b: a - divide(a, b) * b},
    **{"+": operator.add, "-": operator.sub},
    **{"<<": operator.lshift, ">>": operator.rshift},
    **{"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge},
    **{"==": operator.eq, "!=": operator.ne},
    **{"&": operator.and_, "^": operator.xor, "|": operator.or_},
}


def value(tree: Tree, names: dict[str, int]) -> int:
    """What C computes for this tree, with these values of the names."""
    match tree:
        case (sign, only):
            return int(ONE[sign](value(only, names)))
        case ("&&", left, right):
            return int(value(left, names) != 0 and value(right, names) != 0)
        case ("||", left, right):
            return int(value(left, names) != 0 or value(right, names) != 0)
        case (sign, left, right):
            return int(TWO[sign](value(left, names), value(right, names)))
    return names[tree] if isinstance(tree, str) else tree
