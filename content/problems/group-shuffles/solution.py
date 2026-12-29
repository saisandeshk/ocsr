from math import lcm

Shuffle = tuple[int, ...]


def then(p: Shuffle, q: Shuffle) -> Shuffle:
    """The shuffle "first p, then q"."""
    return tuple(p[i] for i in q)


def order(p: Shuffle) -> int:
    """How many repetitions of p bring all cards back."""
    result, seen = 1, set()
    for start in range(len(p)):
        length, i = 0, start
        while i not in seen:
            seen.add(i)
            i = p[i]
            length += 1
        if length:
            result = lcm(result, length)
    return result


def group(shuffles: list[Shuffle]) -> set[Shuffle]:
    """All shuffles that can be made from the given ones."""
    todo = [tuple(range(len(shuffles[0])))]
    found = set(todo)
    for p in todo:
        for q in shuffles:
            r = then(p, q)
            if r not in found:
                found.add(r)
                todo.append(r)
    return found


def cosets(whole: set[Shuffle], part: set[Shuffle]) -> list[frozenset[Shuffle]]:
    """The whole group, cut into the sets {then(h, g) for h in part}."""
    return list({frozenset(then(h, g) for h in part) for g in whole})
