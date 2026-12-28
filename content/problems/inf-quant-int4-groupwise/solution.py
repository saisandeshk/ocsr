import numpy as np


def squeeze(W: np.ndarray, size: int) -> tuple[np.ndarray, np.ndarray]:
    """Two weights per byte, uint8 (M, N / 2),
    and a scale for each group of size weights, (M, N / size). W: (M, N)."""
    groups = W.reshape(len(W), -1, size)
    scales = np.abs(groups).max(axis=2) / 7
    steps = np.where(scales > 0, scales, 1.0)[:, :, None]
    q = (np.rint(groups / steps) + 8).astype(np.uint8).reshape(W.shape)
    return q[:, ::2] | q[:, 1::2] << 4, scales


def unpack(packed: np.ndarray, scales: np.ndarray) -> np.ndarray:
    """The approximate weights, (M, N)."""
    q = np.empty((len(packed), 2 * packed.shape[1]))
    q[:, ::2], q[:, 1::2] = packed & 15, packed >> 4
    size = q.shape[1] // scales.shape[1]
    return (q - 8) * np.repeat(scales, size, axis=1)
