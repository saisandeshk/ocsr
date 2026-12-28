def largest_model(memory: int, stage: int, gpus: int) -> int:
    """The largest number of weights whose training state fits into memory
    bytes on each GPU."""
    ...


def fewest_gpus(psi: int, memory: int, stage: int) -> int | None:
    """The smallest number of GPUs with memory bytes each on which psi weights can
    be trained, or None."""
    ...
