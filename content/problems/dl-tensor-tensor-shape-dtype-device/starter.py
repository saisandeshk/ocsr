import numpy as np


def make_tensor_meta(arr: np.ndarray, device: str = "cpu") -> dict:
    """What a tensor would say about itself: {"shape": a tuple, "dtype": a string,
    "device": the string given}."""
    ...


def cast_floats_to_tensor_default(arr: np.ndarray) -> np.ndarray:
    """A float32 copy of a float64 array.

    An array of any other type comes back itself.
    """
    ...


def check_same_device(device_a: str, device_b: str) -> None:
    """Raises a ValueError that names both devices when they differ."""
    ...
