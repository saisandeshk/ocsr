import hashlib


def _one_line(text: str) -> str:
    """The text without real line breaks.

    The backslash comes first, or it would double the new ones.
    """
    return text.replace("\\", "\\\\").replace("\n", "\\n").replace("\r", "\\r")


def build_audit_log(actions: list[tuple[str, str, str]]) -> list[str]:
    """One line `[timestamp] actor: description` for each action."""
    return [
        f"[{time}] {actor}: {what}"
        for time, actor, what in (map(_one_line, action) for action in actions)
    ]


def chain_hashes(lines: list[str]) -> list[str]:
    """For each line the SHA-256 of the hash before it and the line."""
    hashes, last = [], ""
    for line in lines:
        last = hashlib.sha256((last + line).encode()).hexdigest()
        hashes.append(last)
    return hashes


def first_broken(lines: list[str], hashes: list[str]) -> int | None:
    """The index of the first line that does not fit to its hash, or None."""
    for i, (want, got) in enumerate(zip(chain_hashes(lines), hashes)):
        if want != got:
            return i
    return None if len(lines) == len(hashes) else min(len(lines), len(hashes))
