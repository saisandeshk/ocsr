import numpy as np


def pack(
    texts: list[list[int]], length: int, pad: int = 0
) -> tuple[np.ndarray, np.ndarray]:
    """The tokens in rows of this length, (R, length),
    and which text each one belongs to (-1 for padding)."""
    rows: list[tuple[list[int], list[int]]] = []
    for number, text in enumerate(texts):
        text = text[:length]
        for tokens, owner in rows:
            if len(tokens) + len(text) <= length:
                break
        else:
            tokens, owner = [], []
            rows.append((tokens, owner))
        tokens += text
        owner += [number] * len(text)
    fill = lambda row, value: row + [value] * (length - len(row))
    return np.array([fill(t, pad) for t, _ in rows]), np.array(
        [fill(o, -1) for _, o in rows]
    )


def positions(owner: np.ndarray) -> np.ndarray:
    """The place of each token in its own text, counted from 0, (R, length).

    Padding has 0.
    """
    place = np.arange(owner.shape[1])
    starts = np.ones(owner.shape, dtype=bool)
    starts[:, 1:] = owner[:, 1:] != owner[:, :-1]
    begin = np.maximum.accumulate(np.where(starts, place, 0), axis=1)
    return np.where(owner >= 0, place - begin, 0)


def visible(owner: np.ndarray) -> np.ndarray:
    """Which tokens each one may look at: those of its own text up to itself.

    Booleans, (R, length, length).
    """
    same = owner[:, :, None] == owner[:, None, :]
    return np.tril(same) & (owner >= 0)[:, :, None]
