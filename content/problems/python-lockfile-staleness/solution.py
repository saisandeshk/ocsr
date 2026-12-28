import re


def version_key(version: str):
    """Something that compares like the version: a newer version has a larger key."""
    numbers, mark, count = re.fullmatch(r"([\d.]+)(?:(a|b|rc)(\d+))?", version).groups()
    parts = [int(n) for n in numbers.split(".")]
    while parts and parts[-1] == 0:
        parts.pop()
    return parts, ("a", "b", "rc", None).index(mark), int(count or 0)


def outdated(declared: dict[str, str], locked: dict[str, str]) -> list[str]:
    """The declared packages, sorted, that are missing in the lock or locked below
    the lowest version needed."""
    return sorted(
        name
        for name, lowest in declared.items()
        if name not in locked or version_key(locked[name]) < version_key(lowest)
    )
