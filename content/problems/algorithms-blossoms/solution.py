def odd_parts(near: list[list[int]], out: set[int]) -> int:
    seen, odd = set(out), 0
    for start in range(len(near)):
        if start not in seen:
            seen.add(start)
            part = [start]
            for v in part:
                new = set(near[v]) - seen
                seen |= new
                part += new
            odd += len(part) % 2
    return odd


def search(
    near: list[list[int]], partner: list[int | None]
) -> tuple[list[int] | None, set[int]]:
    """returns: a path that gives one more pair, or None, and the odd vertices"""
    base = list(range(len(near)))
    back: dict[int, int] = {}
    todo = [v for v in range(len(near)) if partner[v] is None]
    even = set(todo)

    def way(v: int) -> list[int]:
        path = [v]
        while partner[v] is not None:
            path += [partner[v], back[partner[v]]]
            v = path[-1]
        return path

    def bases(v: int) -> list[int]:
        path = [base[v]]
        while partner[path[-1]] is not None:
            path.append(base[back[partner[path[-1]]]])
        return path

    def shrink(v: int, w: int, common: int) -> set[int]:
        """returns: the bases on the way down from v, which one can now enter from w"""
        inside = set()
        while base[v] != common:
            inside |= {base[v], base[partner[v]]}
            back[v], w = w, partner[v]
            v = back[w]
        return inside

    for v in todo:
        for w in near[v]:
            if base[v] == base[w]:
                continue
            if w not in even and w not in back:
                back[w] = v
                even.add(partner[w])
                todo.append(partner[w])
            elif w in even:
                above = bases(w)
                common = next((b for b in bases(v) if b in above), None)
                if common is None:
                    return way(v)[::-1] + way(w), set()
                inside = shrink(v, w, common) | shrink(w, v, common)
                for u in range(len(near)):
                    if base[u] in inside:
                        base[u] = common
                        if u not in even:
                            even.add(u)
                            todo.append(u)
    return None, set(back) - even


def largest_matching(near: list[list[int]]) -> list[int | None]:
    partner: list[int | None] = [None] * len(near)
    while path := search(near, partner)[0]:
        for v, w in zip(path[::2], path[1::2]):
            partner[v], partner[w] = w, v
    return partner


def bottleneck(near: list[list[int]], partner: list[int | None]) -> set[int]:
    return search(near, partner)[1]
