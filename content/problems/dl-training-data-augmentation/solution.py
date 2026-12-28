import numpy as np


def horizontal_flip(image: np.ndarray) -> np.ndarray:
    """The image with left and right exchanged.

    image: (height, width, channels) or (height, width).
    """
    return image[:, ::-1]


def random_crop(
    image: np.ndarray, crop_h: int, crop_w: int, rng: np.random.Generator
) -> np.ndarray:
    """A window at a random place.

    image: (height, width, ...). The result: (crop_h, crop_w, ...).
    """
    height, width = image.shape[:2]
    top = rng.integers(0, height - crop_h + 1)  # the upper limit is never drawn
    left = rng.integers(0, width - crop_w + 1)
    return image[top : top + crop_h, left : left + crop_w]


def augment(images: np.ndarray, pad: int, rng: np.random.Generator) -> np.ndarray:
    """Every image shifted by up to pad pixels, and mirrored in half of the cases.

    images: (N, height, width, channels). The result has the same shape.
    """
    height, width = images.shape[1:3]
    out = []
    for image in np.pad(images, ((0, 0), (pad, pad), (pad, pad), (0, 0))):
        crop = random_crop(image, height, width, rng)
        out.append(horizontal_flip(crop) if rng.random() < 0.5 else crop)
    return np.stack(out)
