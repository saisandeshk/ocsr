import re


def parse(reference: str) -> dict[str, str | None]:
    """The registry, name, tag and digest of an image,
    with what was left out filled in."""
    rest, at, digest = reference.partition("@")
    if at and not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        raise ValueError(f"no valid digest in {reference!r}")
    first, slash, path = rest.partition("/")
    if slash and ("." in first or ":" in first or first == "localhost"):
        registry, rest = first, path
    else:
        registry = "docker.io"
    name, _, tag = rest.partition(":")
    if registry == "docker.io" and "/" not in name:
        name = "library/" + name
    return {
        "registry": registry,
        "name": name,
        "tag": tag or (None if digest else "latest"),
        "digest": digest or None,
    }


def moving(references: list[str]) -> list[str]:
    """The references without a digest: tomorrow they may mean another image."""
    return [reference for reference in references if parse(reference)["digest"] is None]
