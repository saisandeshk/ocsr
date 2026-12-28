import numpy as np


def _is_float(x: np.ndarray) -> bool:
    return np.issubdtype(x.dtype, np.floating)


def _alike(a: np.ndarray, b: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Both as arrays of the type that their result has.

    Whole numbers have no say once there is a float.
    """
    a, b = np.asarray(a), np.asarray(b)
    floats = [x.dtype for x in (a, b) if _is_float(x)]
    dtype = np.result_type(*(floats or (a.dtype, b.dtype)))
    return a.astype(dtype), b.astype(dtype)


def add(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """a + b, element by element, in PyTorch's type for the result."""
    a, b = _alike(a, b)
    return a + b


def sub(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """a - b, element by element, in PyTorch's type for the result."""
    a, b = _alike(a, b)
    return a - b


def mul(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """a times b, element by element, in PyTorch's type for the result."""
    a, b = _alike(a, b)
    return a * b


def div(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """a divided by b, element by element and never rounded down.

    Whole numbers give float32.
    """
    a, b = _alike(a, b)
    if not _is_float(a):
        a, b = a.astype(np.float32), b.astype(np.float32)
    return a / b


def power(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """a to the power of b, element by element, in PyTorch's type for the result."""
    a, b = _alike(a, b)
    return a**b
