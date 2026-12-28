import re


def parse(reference: str) -> dict[str, str | None]:
    """The registry, name, tag and digest of an image,
    with what was left out filled in."""
    ...


def moving(references: list[str]) -> list[str]:
    """The references without a digest: tomorrow they may mean another image."""
    ...
