Table = list[list[int]]


def generators(s: Table) -> list[int]:
    """Elements from which all others can be made, found in order."""
    ...


def renaming(s: Table, t: Table) -> list[int] | None:
    """A list f with f[s[a][b]] == t[f[a]][f[b]], each element used once, or None."""
    ...
