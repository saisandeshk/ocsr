from _load import load_solution

closure = load_solution("dbdesign-closure-keys").closure
keys = load_solution("dbdesign-closure-keys").keys

Rule = tuple[set[str], set[str]]


def minimal_cover(rules: list[Rule]) -> list[Rule]:
    """The same rules with one column on each right side and nothing superfluous."""
    cover = [(set(left), {c}) for left, right in rules for c in sorted(right - left)]
    for left, right in cover:
        for c in sorted(left):
            if right <= closure(left - {c}, cover):
                left.remove(c)  # changes the rule in the cover as well
    for rule in list(cover):
        rest = [other for other in cover if other is not rule]
        if rule[1] <= closure(rule[0], rest):
            cover = rest
    return cover


def third_normal_form(columns: set[str], rules: list[Rule]) -> list[set[str]]:
    """The columns of each table: one for each left side of the minimal cover, and one
    with a key if none of the others has it."""
    tables: dict[frozenset, set[str]] = {}  # left side -> all columns of its table
    for left, right in minimal_cover(rules):
        tables.setdefault(frozenset(left), set(left)).update(right)
    kept: list[set[str]] = []
    for table in sorted(tables.values(), key=len, reverse=True):
        if not any(table <= larger for larger in kept):
            kept.append(table)
    if not any(closure(table, rules) >= columns for table in kept):
        kept.append(keys(columns, rules)[0])
    return kept
