import numpy as np

from _load import load_solution

rope = load_solution("seq-embeddings-rope")
compute_rope_angles, apply_rope = rope.compute_rope_angles, rope.apply_rope


def turn_2d(x: np.ndarray, rows: np.ndarray, columns: np.ndarray) -> np.ndarray:
    """Vectors (N, d) with their first half turned by the row of the patch,
    and the second half by its column."""
    ...


def scores(
    q: np.ndarray, k: np.ndarray, rows: np.ndarray, columns: np.ndarray
) -> np.ndarray:
    """The dot product of every query with every key after turning, (N, N).

    q, k: (N, d).
    """
    ...
