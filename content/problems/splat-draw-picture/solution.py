import numpy as np


def draw(
    means: np.ndarray,
    covs: np.ndarray,
    colors: np.ndarray,
    opacity: np.ndarray,
    depth: np.ndarray,
    shape: tuple[int, int],
    background: np.ndarray,
) -> np.ndarray:
    """A picture (H, W, 3) of flat, soft spots, the nearest one in front.

    means: (N, 2) and covs: (N, 2, 2) in pixels, colors: (N, 3), opacity: (N,),
    depth: (N,), shape: (H, W), background: (3,).
    """
    picture = np.zeros((*shape, 3))
    left = np.ones(shape)  # the light that no spot has stopped yet
    inverse = np.linalg.inv(covs)
    reach = 3 * np.sqrt(np.diagonal(covs, axis1=1, axis2=2))
    first = np.maximum(np.ceil(means - reach), 0).astype(int)
    last = np.floor(np.minimum(means + reach, [shape[1] - 1, shape[0] - 1])).astype(int)
    for i in np.argsort(depth, kind="stable"):
        (x0, y0), (x1, y1) = first[i], last[i]
        if x0 > x1 or y0 > y1:
            continue
        x = np.arange(x0, x1 + 1) - means[i, 0]
        y = np.arange(y0, y1 + 1)[:, None] - means[i, 1]
        (a, b), (_, c) = inverse[i]
        far = a * x * x + 2 * b * x * y + c * y * y
        stops = np.where(far <= 9, opacity[i] * np.exp(-far / 2), 0)
        box = slice(y0, y1 + 1), slice(x0, x1 + 1)
        picture[box] += (left[box] * stops)[:, :, None] * colors[i]
        left[box] *= 1 - stops
    return picture + left[:, :, None] * background
