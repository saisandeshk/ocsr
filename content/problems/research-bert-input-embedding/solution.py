import numpy as np


def bert_row(
    a: list[int], b: list[int] | None, max_len: int, cls: int, sep: int
) -> tuple[list[int], list[int]]:
    """The tokens and the segments of one text or one pair, shortened to max_len."""
    if b is None:
        a = a[: max_len - 2]
        return [cls, *a, sep], [0] * (len(a) + 2)
    room = max_len - 3
    while len(a) + len(b) > room:
        if len(a) > len(b):
            a = a[:-1]
        else:
            b = b[:-1]
    return [cls, *a, sep, *b, sep], [0] * (len(a) + 2) + [1] * (len(b) + 1)


def bert_batch(
    pairs: list[tuple[list[int], list[int] | None]],
    max_len: int,
    cls: int,
    sep: int,
    pad: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The tokens, the segments and the mask of N texts or pairs of texts, (N, T) each,
    T at most max_len."""
    rows = [bert_row(a, b, max_len, cls, sep) for a, b in pairs]
    shape = len(rows), max(len(tokens) for tokens, _ in rows)
    ids, segments, mask = (
        np.full(shape, pad),
        np.zeros(shape, dtype=int),
        np.zeros(shape, dtype=int),
    )
    for i, (tokens, parts) in enumerate(rows):
        ids[i, : len(tokens)], segments[i, : len(tokens)], mask[i, : len(tokens)] = (
            tokens,
            parts,
            1,
        )
    return ids, segments, mask


def bert_input_embedding(
    token_ids: np.ndarray,
    segment_ids: np.ndarray,
    tok_table: np.ndarray,
    seg_table: np.ndarray,
    pos_table: np.ndarray,
) -> np.ndarray:
    """The sum of three vectors for each token, (..., T, d).

    token_ids, segment_ids: (..., T). tok_table: (V, d). seg_table: (2, d).
    pos_table: (max_len, d).
    """
    return (
        tok_table[token_ids] + seg_table[segment_ids] + pos_table[: token_ids.shape[-1]]
    )
