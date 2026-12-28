from collections import Counter


def divide(failures: list[dict], share: float) -> tuple[list, list]:
    """The ids for the training and the ids that are held back,
    the same share of each kind."""
    ...


def verdict(before: dict, after: dict, trained: set) -> dict[str, float | None]:
    """What the training has done to the cases it has seen, to those it has not,
    and to what worked before."""
    ...
