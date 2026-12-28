def make_index(recipes: dict[str, list[str]]) -> dict[str, set[str]]:
    """For each ingredient, the names of the recipes that contain it."""
    index: dict[str, set[str]] = {}
    for name, ingredients in recipes.items():
        for ingredient in ingredients:
            index.setdefault(ingredient, set()).add(name)
    return index


def find(index: dict[str, set[str]], wanted: list[str], without: list[str]) -> set[str]:
    """The names of all recipes that contain everything in `wanted`
    and nothing in `without`."""
    found = set().union(*index.values())
    for ingredient in wanted:
        found &= index.get(ingredient, set())
    for ingredient in without:
        found -= index.get(ingredient, set())
    return found
