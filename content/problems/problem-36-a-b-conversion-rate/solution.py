import hashlib


def arm(visitor: str, experiment: str, traffic: float) -> str | None:
    """"control" or "treatment" for a visitor who is part
    of the experiment, or else None."""
    if bucket(f"{experiment}/traffic/{visitor}") >= traffic:
        return None
    return "treatment" if bucket(f"{experiment}/side/{visitor}") < 0.5 else "control"


# Ready to use:


def bucket(text: str) -> float:
    """A number in [0, 1) that looks random and is always the same for the same text."""
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "big") / 2**64
