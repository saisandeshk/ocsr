import numpy as np


def cast_to_dtype(x: np.ndarray, dtype: str) -> np.ndarray:
    """A float32 array rounded to "float16", "float32" or "bfloat16".

    The last one comes back as float32.
    """
    if dtype != "bfloat16":
        with np.errstate(over="ignore"):
            return x.astype(dtype)
    bits = x.view(np.uint32)
    is_odd = (bits >> 16) & 1
    rounded = (
        bits + 0x7FFF + is_odd
    ) & 0xFFFF0000  # half a step for odd numbers, a little less for even ones
    return np.where(np.isnan(x), x, rounded.view(np.float32))


def detect_underflow(original: np.ndarray, casted: np.ndarray) -> np.ndarray:
    """True where a number that was not 0 became 0."""
    return (original != 0) & (casted == 0)


def detect_overflow(casted: np.ndarray) -> np.ndarray:
    """True where a number became infinite."""
    return np.isinf(casted)
