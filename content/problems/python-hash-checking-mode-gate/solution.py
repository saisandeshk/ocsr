import re

Packages = list[tuple[str, list[str]]]


def read_list(text: str) -> Packages:
    """The packages of a list with their hashes,
    as (package, hashes) in the order of the text."""
    packages = []
    for line in re.sub(r"\\[ \t]*\n", " ", text).splitlines():
        words = line.partition("#")[0].split()
        if words:
            hashes = [
                word.removeprefix("--hash=")
                for word in words[1:]
                if word.startswith("--hash=")
            ]
            packages.append((words[0], hashes))
    return packages


def refused(packages: Packages, arrived: dict[str, str]) -> list[str]:
    """The names of the packages that must not be installed: if one has a hash,
    each needs a fixed version and a match."""
    if not any(hashes for _, hashes in packages):
        return []
    bad = []
    for package, hashes in packages:
        name = re.match(r"[\w.-]+", package)[0]
        if "==" not in package or arrived.get(name) not in hashes:
            bad.append(name)
    return bad
