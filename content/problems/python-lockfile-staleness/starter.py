import re


def version_key(version: str):
    """Something that compares like the version: a newer version has a larger key."""
    ...


def outdated(declared: dict[str, str], locked: dict[str, str]) -> list[str]:
    """The declared packages, sorted, that are missing in the lock or locked below
    the lowest version needed."""
    ...
