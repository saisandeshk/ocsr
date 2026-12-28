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
    if op_name not in FP16_OPS | FP32_OPS:
        raise ValueError(f"nobody has said which type {op_name!r} needs")
    return op_name in FP16_OPS


def autocast_dtype_for(op_name: str) -> str:
    """The type of its inputs, "float16" or "float32"."""
    return "float16" if should_run_in_fp16(op_name) else "float32"


def autocast(op_name: str, op: Callable, *inputs: np.ndarray) -> np.ndarray:
    """What op returns for the inputs in the right type. Only floats are cast."""
    dtype = autocast_dtype_for(op_name)
    return op(
        *(x.astype(dtype) if np.issubdtype(x.dtype, np.floating) else x for x in inputs)
    )
