def without_ending(name: str, *endings: str) -> str:
    """The name without the longest of the endings that it has.

    A name that is only the ending stays.
    """
    for ending in sorted(endings, key=len, reverse=True):
        if name.endswith(ending) and name != ending:
            return name.removesuffix(ending)
    return name


def file_line(line: str) -> tuple[int, str, str]:
    """(size, date, name) from a line of a listing. The name may contain blanks."""
    size, date, name = line.strip().split(maxsplit=2)
    return int(size), date, name


def read_settings(text: str) -> dict[str, str]:
    """The keys and values of lines "key = value".

    Empty lines and comments with # are left out.
    """
    found: dict[str, str] = {}
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.strip().startswith("#"):
            continue
        key, sign, value = line.partition("=")
        if not sign:
            raise ValueError(f"line {number} has no '=': {line!r}")
        found[key.strip()] = value.strip()
    return found
