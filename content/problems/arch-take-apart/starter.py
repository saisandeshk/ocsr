def waves(uses: dict[str, set[str]]) -> list[list[list[str]]]:
    """The groups of modules, in the order in which they can leave."""
    ...


def cuts(uses: dict[str, set[str]], group: list[str]) -> list[tuple[str, str]]:
    """The single uses without which the group would fall apart."""
    ...
