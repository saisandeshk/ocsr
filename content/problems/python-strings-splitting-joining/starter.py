def without_ending(name: str, *endings: str) -> str:
    """The name without the longest of the endings that it has.

    A name that is only the ending stays.
    """
    ...


def file_line(line: str) -> tuple[int, str, str]:
    """(size, date, name) from a line of a listing. The name may contain blanks."""
    ...


def read_settings(text: str) -> dict[str, str]:
    """The keys and values of lines "key = value".

    Empty lines and comments with # are left out.
    """
    ...
