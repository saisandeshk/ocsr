import hashlib


def build_audit_log(actions: list[tuple[str, str, str]]) -> list[str]:
    """One line `[timestamp] actor: description` for each action."""
    ...


def chain_hashes(lines: list[str]) -> list[str]:
    """For each line the SHA-256 of the hash before it and the line."""
    ...


def first_broken(lines: list[str], hashes: list[str]) -> int | None:
    """The index of the first line that does not fit to its hash, or None."""
    ...
