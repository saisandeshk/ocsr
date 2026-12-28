import numpy as np


def sample(img: np.ndarray, y: np.ndarray, x: np.ndarray) -> np.ndarray:
    """The values of a picture, (H, W), at the rows y and columns x,
    two arrays of the same shape."""
    H, W = img.shape
    y, x = np.clip(y, 0, H - 1), np.clip(x, 0, W - 1)
    y0, x0 = np.floor(y).astype(int), np.floor(x).astype(int)
    y1, x1 = np.minimum(y0 + 1, H - 1), np.minimum(x0 + 1, W - 1)
    t, u = y - y0, x - x0
    top = (1 - u) * img[y0, x0] + u * img[y0, x1]
    bottom = (1 - u) * img[y1, x0] + u * img[y1, x1]
    return (1 - t) * top + t * bottom


def bilinear_resize(img: np.ndarray, out_h: int, out_w: int) -> np.ndarray:
    """The picture, (H, W), in a new size, (out_h, out_w), covering the same area."""
    H, W = img.shape
    rows = (np.arange(out_h) + 0.5) * H / out_h - 0.5
    columns = (np.arange(out_w) + 0.5) * W / out_w - 0.5
    return sample(img, *np.meshgrid(rows, columns, indexing="ij"))
