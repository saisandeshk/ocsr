Version = tuple[int, ...]
Wishes = dict[str, tuple[Version, Version]]


def resolve(
    wants: Wishes, releases: dict[str, dict[Version, Wishes]]
) -> dict[str, Version]:
    """One version for each package that is needed,
    so that every wish (low <= version < high) is met.

    releases[package][version]: what this version needs, in the same form as wants.
    """

    def search(open_: list, chosen: dict[str, Version]) -> dict[str, Version] | None:
        if not open_:
            return chosen
        (package, (low, high)), *rest = open_
        if package in chosen:
            return search(rest, chosen) if low <= chosen[package] < high else None
        for version, needs in sorted(releases.get(package, {}).items(), reverse=True):
            if low <= version < high:
                found = search([*needs.items(), *rest], {**chosen, package: version})
                if found is not None:
                    return found
        return None

    found = search(list(wants.items()), {})
    if found is None:
        raise ValueError(f"no versions of {', '.join(wants)} get along")
    return found
