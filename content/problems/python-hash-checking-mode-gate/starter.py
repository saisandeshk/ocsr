import re

Packages = list[tuple[str, list[str]]]


def read_list(text: str) -> Packages:
    """The packages of a list with their hashes,
    as (package, hashes) in the order of the text."""
    ...


def refused(packages: Packages, arrived: dict[str, str]) -> list[str]:
    """The names of the packages that must not be installed: if one has a hash,
    each needs a fixed version and a match."""
    ...
