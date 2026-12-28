import ast
import math
import operator

BINARY = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}


def calculate(text: str) -> int | float:
    """The value of a sum. A ValueError says what is wrong with anything else."""
    try:
        tree = ast.parse(text.strip(), mode="eval")
    except SyntaxError:
        raise ValueError("not an expression") from None
    return _value(tree.body)


def _value(node: ast.expr) -> int | float:
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in BINARY:
        a, b = _value(node.left), _value(node.right)
        if (
            isinstance(node.op, ast.Pow)
            and abs(a) not in (0, 1)
            and b > 0
            and b * math.log10(abs(a)) > 1000
        ):
            raise ValueError("too large")
        try:
            result = BINARY[type(node.op)](a, b)
        except ZeroDivisionError:
            raise ValueError("division by zero") from None
        except OverflowError:
            raise ValueError("too large") from None
        if isinstance(result, complex):
            raise ValueError("not a real number")
        return result
    if isinstance(node, ast.UnaryOp) and type(node.op) in UNARY:
        return UNARY[type(node.op)](_value(node.operand))
    refused = node.op if isinstance(node, (ast.BinOp, ast.UnaryOp)) else node
    raise ValueError(f"not allowed: {type(refused).__name__}")
