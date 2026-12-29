from itertools import combinations

Rule = tuple[set[str], set[str]]


def closure(columns: set[str], rules: list[Rule]) -> set[str]:
    """All columns that these columns determine, themselves included."""
    ...


def keys(columns: set[str], rules: list[Rule]) -> list[set[str]]:
    """All smallest sets that determine every column of the table, the ones with
    fewer columns first."""
    ...
