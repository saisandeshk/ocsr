Version = tuple[int, ...]
Wishes = dict[str, tuple[Version, Version]]


def resolve(
    wants: Wishes, releases: dict[str, dict[Version, Wishes]]
) -> dict[str, Version]:
    """One version for each package that is needed,
    so that every wish (low <= version < high) is met.

    releases[package][version]: what this version needs, in the same form as wants.
    """
    ...
