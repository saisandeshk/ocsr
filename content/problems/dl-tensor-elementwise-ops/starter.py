import numpy as np


def add(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """a + b, element by element, in PyTorch's type for the result."""
    ...


def sub(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """a - b, element by element, in PyTorch's type for the result."""
    ...


def mul(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """a times b, element by element, in PyTorch's type for the result."""
    ...


def div(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """a divided by b, element by element and never rounded down.

    Whole numbers give float32.
    """
    ...


def power(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """a to the power of b, element by element, in PyTorch's type for the result."""
    ...
