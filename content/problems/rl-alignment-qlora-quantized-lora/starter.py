import numpy as np

from _load import load_solution

lora_forward = load_solution("rl-alignment-lora-low-rank-adapters").lora_forward


def compute_int8_scale(weight: np.ndarray, per_row: bool = False) -> float | np.ndarray:
    """The scale with which the largest absolute value becomes 127: a float,
    or (out, 1) for a matrix (out, in)."""
    ...


def quantize_int8(weight: np.ndarray, scale: float | np.ndarray) -> np.ndarray:
    """The nearest whole numbers of weight / scale, from -128 to 127, as int8."""
    ...


def dequantize_int8(
    quantized_weight: np.ndarray, scale: float | np.ndarray
) -> np.ndarray:
    """The approximate weights, as float32."""
    ...


def qlora_linear_forward(
    x: np.ndarray,
    quantized_weight: np.ndarray,
    scale: float | np.ndarray,
    lora_A: np.ndarray,
    lora_B: np.ndarray,
    alpha: float,
    rank: int,
) -> np.ndarray:
    """A LoRA layer whose frozen matrix is stored in 8 bits.

    x: (N, in). quantized_weight: (out, in). Result: (N, out).
    """
    ...
