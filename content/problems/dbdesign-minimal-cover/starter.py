from _load import load_solution

closure = load_solution("dbdesign-closure-keys").closure
keys = load_solution("dbdesign-closure-keys").keys

Rule = tuple[set[str], set[str]]


def minimal_cover(rules: list[Rule]) -> list[Rule]:
    """The same rules with one column on each right side and nothing superfluous."""
    ...


def third_normal_form(columns: set[str], rules: list[Rule]) -> list[set[str]]:
    """The columns of each table: one for each left side of the minimal cover, and one
    with a key if none of the others has it."""
    ...
