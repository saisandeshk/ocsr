import numpy as np


def bert_batch(
    pairs: list[tuple[list[int], list[int] | None]],
    max_len: int,
    cls: int,
    sep: int,
    pad: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The tokens, the segments and the mask of N texts or pairs of texts, (N, T) each,
    T at most max_len."""
    ...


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
    ...
