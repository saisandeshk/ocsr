def zero_memory_per_gpu(psi: float, N: int, stage: int) -> float:
    """The bytes of training state on each of N GPUs for psi weights,
    at a stage of ZeRO from 0 to 3."""
    ...


def lowest_stage(psi: float, N: int, memory: float) -> int | None:
    """The lowest stage whose state fits into memory bytes on each GPU, or None."""
    ...
