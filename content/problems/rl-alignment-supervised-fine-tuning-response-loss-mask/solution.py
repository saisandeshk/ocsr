import numpy as np


def answer_mask(ids: list[int] | np.ndarray, start: list[int], end: int) -> np.ndarray:
    """True for every token of an answer, its end mark included.

    An answer begins behind the ids of `start`.
    """
    ids, start = list(ids), list(start)
    mask, found, at = np.zeros(len(ids), dtype=bool), False, 0
    while at < len(ids):
        if ids[at : at + len(start)] != start:
            at += 1
            continue
        found, first = True, at + len(start)
        at = ids.index(end, first) + 1 if end in ids[first:] else len(ids)
        mask[first:at] = True
    if not found:
        raise ValueError(f"the start mark {start} is not in the ids")
    return mask


def labels(
    ids: list[int] | np.ndarray, start: list[int], end: int, ignore: int = -100
) -> np.ndarray:
    """The tokens of the answers, and `ignore` everywhere else."""
    return np.where(answer_mask(ids, start, end), ids, ignore)
