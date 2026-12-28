import numpy as np

from _load import load_solution

lora_forward = load_solution("rl-alignment-lora-low-rank-adapters").lora_forward


def compute_int8_scale(weight: np.ndarray, per_row: bool = False) -> float | np.ndarray:
    """The scale with which the largest absolute value becomes 127: a float,
    or (out, 1) for a matrix (out, in)."""
    largest = (
        np.abs(weight).max(axis=1, keepdims=True) if per_row else np.abs(weight).max()
    )
    scale = np.where(largest == 0, 1, largest / 127)
    return scale if per_row else float(scale)


def quantize_int8(weight: np.ndarray, scale: float | np.ndarray) -> np.ndarray:
    """The nearest whole numbers of weight / scale, from -128 to 127, as int8."""
    return np.clip(np.round(weight / scale), -128, 127).astype(np.int8)


def dequantize_int8(
    quantized_weight: np.ndarray, scale: float | np.ndarray
) -> np.ndarray:
    """The approximate weights, as float32."""
    return (quantized_weight * np.asarray(scale, dtype=np.float32)).astype(np.float32)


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
    output, _ = lora_forward(
        x, dequantize_int8(quantized_weight, scale), None, lora_A, lora_B, alpha, rank
    )
    return output
