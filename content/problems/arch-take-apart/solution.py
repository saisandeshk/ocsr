def waves(uses: dict[str, set[str]]) -> list[list[list[str]]]:
    """The groups of modules, in the order in which they can leave."""
    users = _turned(uses)
    # Along the users first, so that the groups come out with the used ones first.
    order, visited = [], set()
    for module in users:
        _walk(module, users, visited, order)
    group_of, result = {}, []
    visited = set()
    for module in reversed(order):
        if module not in visited:
            group = []
            _walk(module, uses, visited, group)
            outside = {b for a in group for b in uses[a]} - set(group)
            wave = max((group_of[b] + 1 for b in outside), default=0)
            group_of.update(dict.fromkeys(group, wave))
            if wave == len(result):
                result.append([])
            result[wave].append(sorted(group))
    return [sorted(wave) for wave in result]


def cuts(uses: dict[str, set[str]], group: list[str]) -> list[tuple[str, str]]:
    """The single uses without which the group would fall apart."""
    inside = {a: uses[a] & set(group) - {a} for a in group}
    found = []
    for a in sorted(group):
        for b in sorted(inside[a]):
            without = inside | {a: inside[a] - {b}}
            for graph in (without, _turned(without)):
                reached = []
                _walk(a, graph, set(), reached)
                if len(reached) < len(group):
                    found.append((a, b))
                    break
    return found


def _turned(graph):
    """The same graph with all arrows turned around."""
    result = {node: [] for node in graph}
    for a, targets in graph.items():
        for b in targets:
            result[b].append(a)
    return result


def _walk(start, graph, visited, finished):
    """Visits all that can be reached and appends each node when it is finished."""
    if start in visited:
        return
    visited.add(start)
    path = [(start, iter(graph[start]))]
    while path:
        node, targets = path[-1]
        for target in targets:
            if target not in visited:
                visited.add(target)
                path.append((target, iter(graph[target])))
                break
        else:
            path.pop()
            finished.append(node)
