from collections import defaultdict
from itertools import product


def _walk(start, ways: dict, number: int) -> list | None:
    """Uses each line once. ways[corner] lists pairs (next corner, name of the line)."""
    stack, done, used = [start], [], set()
    while stack:
        out = ways[stack[-1]]
        while out and out[-1][1] in used:
            out.pop()
        if out:
            corner, line = out.pop()
            used.add(line)
            stack.append(corner)
        else:
            done.append(stack.pop())
    return done[::-1] if len(used) == number else None


def stroke(lines: list[tuple]) -> list | None:
    """The corners in the order of the pen, or None if one stroke is not enough."""
    ways = defaultdict(list)
    for name, (a, b) in enumerate(lines):
        ways[a].append((b, name))
        ways[b].append((a, name))
    odd = [corner for corner, out in ways.items() if len(out) % 2]
    if len(odd) > 2:
        return None
    return _walk(odd[0] if odd else lines[0][0], ways, len(lines))


def all_codes(symbols: str, length: int) -> str:
    """A shortest string that contains every code of this length."""
    if length == 1:
        return symbols
    codes = ["".join(code) for code in product(symbols, repeat=length)]
    ways = defaultdict(list)
    for code in codes:
        ways[code[:-1]].append((code[1:], code))
    way = _walk(codes[0][:-1], ways, len(codes))
    # The corner that a code leads to ends with the last character of the code.
    return way[0] + "".join(corner[-1] for corner in way[1:])
