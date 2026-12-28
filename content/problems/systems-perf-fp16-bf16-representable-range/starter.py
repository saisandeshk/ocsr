import numpy as np


def cast_to_dtype(x: np.ndarray, dtype: str) -> np.ndarray:
    """A float32 array rounded to "float16", "float32" or "bfloat16".

    The last one comes back as float32.
    """
    ...


def detect_underflow(original: np.ndarray, casted: np.ndarray) -> np.ndarray:
    """True where a number that was not 0 became 0."""
    ...


def detect_overflow(casted: np.ndarray) -> np.ndarray:
    """True where a number became infinite."""
    ...
