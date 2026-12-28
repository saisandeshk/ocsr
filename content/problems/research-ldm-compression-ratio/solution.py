import numpy as np


class PatchCoder:
    """Writes each patch of f by f pixels as c numbers,
    and turns them into pixels again."""

    def __init__(self, pictures: np.ndarray, f: int, c: int):
        """Learns the mean patch, the c main directions,
        and the scale from pictures (N, H, W, C)."""
        self.f = f
        patches = cut(pictures, f)
        patches = patches.reshape(-1, patches.shape[-1])
        self.mean = patches.mean(axis=0)
        self.directions = np.linalg.svd(patches - self.mean, full_matrices=False)[2][:c]
        self.scale = 1.0
        self.scale = self.encode(pictures).std()

    def encode(self, pictures: np.ndarray) -> np.ndarray:
        """The short form (N, H / f, W / f, c) of pictures (N, H, W, C)."""
        return (cut(pictures, self.f) - self.mean) @ self.directions.T / self.scale

    def decode(self, latents: np.ndarray) -> np.ndarray:
        """The pictures (N, H, W, C) that belong to short forms (N, H / f, W / f, c)."""
        return join(latents * self.scale @ self.directions + self.mean, self.f)


# Ready to use:


def cut(pictures: np.ndarray, f: int) -> np.ndarray:
    """The patches (N, H / f, W / f, f * f * C) of pictures (N, H, W, C)."""
    n, h, w, c = pictures.shape
    return (
        pictures.reshape(n, h // f, f, w // f, f, c)
        .swapaxes(2, 3)
        .reshape(n, h // f, w // f, f * f * c)
    )


def join(patches: np.ndarray, f: int) -> np.ndarray:
    """The pictures (N, H, W, C) that were cut into these patches."""
    n, h, w, d = patches.shape
    return (
        patches.reshape(n, h, w, f, f, d // f**2)
        .swapaxes(2, 3)
        .reshape(n, h * f, w * f, d // f**2)
    )


def soft_pictures(n: int, rng: np.random.Generator) -> np.ndarray:
    """Pictures (n, 32, 32, 3) with two broad waves of light and a warm or cold tint."""
    y, x = np.mgrid[0:32, 0:32] / 32
    a, b = rng.uniform(-0.6, 0.6, size=(2, n, 2, 1, 1))
    light = np.sin(2 * np.pi * (a * x + b * y + rng.random((n, 2, 1, 1)))).sum(axis=1)
    return light[..., None] + rng.normal(size=(n, 1, 1, 1)) * np.array([1.0, 0.0, -1.0])
