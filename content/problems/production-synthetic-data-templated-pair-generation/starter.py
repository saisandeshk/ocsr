import hashlib
import string


def make_pairs(rows: list[dict], templates: list[tuple[str, str]]) -> list[dict]:
    """Questions and answers for all rows, as dicts with "question", "answer" and "row".

    Questions that have more than one answer are left out.
    """
    ...


def split(pairs: list[dict], share: float, seed: int) -> tuple[list[dict], list[dict]]:
    """The pairs for the training and those for the test.

    All pairs of a row stay together.
    """
    ...


# Ready to use:


def chance(row: int, seed: int) -> float:
    digest = hashlib.blake2b(f"{seed} {row}".encode(), digest_size=8).digest()
    return int.from_bytes(digest) / 2**64
