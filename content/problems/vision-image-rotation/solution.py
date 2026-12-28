import numpy as np


def rotate_forward(img: np.ndarray, angle_deg: float) -> np.ndarray:
    """The picture, (H, W), turned counterclockwise by putting each pixel
    where it lands."""
    y, x, inside = _landing(img.shape, angle_deg)
    out = np.zeros_like(img)
    out[y[inside], x[inside]] = img[inside]
    return out


def rotate_nearest(img: np.ndarray, angle_deg: float) -> np.ndarray:
    """The picture, (H, W), turned counterclockwise by asking each new
    place where it was."""
    y, x, inside = _landing(img.shape, -angle_deg)
    out = np.zeros_like(img)
    out[inside] = img[y[inside], x[inside]]
    return out


def _landing(shape, angle_deg):
    # For each pixel: the row and the column where it lands,
    # and whether this is in the picture.
    H, W = shape
    y, x = np.indices(shape)
    dy, dx = y - (H - 1) / 2, x - (W - 1) / 2
    cos, sin = np.cos(np.radians(angle_deg)), np.sin(np.radians(angle_deg))
    y = np.rint(cos * dy - sin * dx + (H - 1) / 2).astype(int)
    x = np.rint(sin * dy + cos * dx + (W - 1) / 2).astype(int)
    return y, x, (0 <= y) & (y < H) & (0 <= x) & (x < W)
