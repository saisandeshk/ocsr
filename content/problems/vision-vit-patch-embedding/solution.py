import numpy as np

from _load import load_solution

patchify = load_solution("vision-vit-patchify").patchify


def patch_embedding(
    image: np.ndarray, kernel: np.ndarray, bias: np.ndarray
) -> np.ndarray:
    """A vector for each patch of an image (C, H, W) of any size, (N, D).

    kernel: (D, C, p, p). bias: (D,).
    """
    p = kernel.shape[-1]
    _, H, W = image.shape
    filled = np.pad(image, ((0, 0), (0, -H % p), (0, -W % p)))
    return patchify(filled, p) @ kernel.reshape(len(kernel), -1).T + bias


def embed_batch(
    images: list[np.ndarray], kernel: np.ndarray, bias: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The vectors of all images, (B, N_max, D),
    and where they stand for a real patch, (B, N_max)."""
    each = [patch_embedding(image, kernel, bias) for image in images]
    longest = max(len(tokens) for tokens in each)
    batch, real = (
        np.zeros((len(each), longest, len(kernel))),
        np.zeros((len(each), longest), dtype=bool),
    )
    for i, tokens in enumerate(each):
        batch[i, : len(tokens)], real[i, : len(tokens)] = tokens, True
    return batch, real
