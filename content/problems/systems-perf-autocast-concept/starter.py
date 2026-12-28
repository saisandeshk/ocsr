from collections.abc import Callable

import numpy as np

FP16_OPS = {"matmul", "linear", "conv2d", "relu"}
FP32_OPS = {
    "softmax",
    "log_softmax",
    "layer_norm",
    "batch_norm",
    "cross_entropy",
    "sum",
    "mean",
    "exp",
    "log",
}


def should_run_in_fp16(op_name: str) -> bool:
    """Whether this operation runs with 16 bits.

    A ValueError for one that is in neither set.
    """
    ...


def autocast_dtype_for(op_name: str) -> str:
    """The type of its inputs, "float16" or "float32"."""
    ...


def autocast(op_name: str, op: Callable, *inputs: np.ndarray) -> np.ndarray:
    """What op returns for the inputs in the right type. Only floats are cast."""
    ...
