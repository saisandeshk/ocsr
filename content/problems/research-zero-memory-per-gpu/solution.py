# For each stage: the bytes of a weight that every GPU keeps, and those that are spread.
_WHOLE_AND_SPREAD = [(16, 0), (4, 12), (2, 14), (0, 16)]


def zero_memory_per_gpu(psi: float, N: int, stage: int) -> float:
    """The bytes of training state on each of N GPUs for psi weights,
    at a stage of ZeRO from 0 to 3."""
    whole, spread = _WHOLE_AND_SPREAD[stage]
    return whole * psi + spread * psi / N


def lowest_stage(psi: float, N: int, memory: float) -> int | None:
    """The lowest stage whose state fits into memory bytes on each GPU, or None."""
    return next(
        (stage for stage in range(4) if zero_memory_per_gpu(psi, N, stage) <= memory),
        None,
    )
