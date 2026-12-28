def make_index(recipes: dict[str, list[str]]) -> dict[str, set[str]]:
    """For each ingredient, the names of the recipes that contain it."""
    ...


def find(index: dict[str, set[str]], wanted: list[str], without: list[str]) -> set[str]:
    """The names of all recipes that contain everything in `wanted`
    and nothing in `without`."""
    ...
