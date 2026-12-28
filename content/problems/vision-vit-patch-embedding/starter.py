import numpy as np

from _load import load_solution

patchify = load_solution("vision-vit-patchify").patchify


def patch_embedding(
    image: np.ndarray, kernel: np.ndarray, bias: np.ndarray
) -> np.ndarray:
    """A vector for each patch of an image (C, H, W) of any size, (N, D).

    kernel: (D, C, p, p). bias: (D,).
    """
    ...


def embed_batch(
    images: list[np.ndarray], kernel: np.ndarray, bias: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The vectors of all images, (B, N_max, D),
    and where they stand for a real patch, (B, N_max)."""
    ...
