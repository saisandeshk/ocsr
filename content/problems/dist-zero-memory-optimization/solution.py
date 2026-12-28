# For each stage: the bytes of a weight that every GPU keeps, and those that are spread.
_WHOLE_AND_SPREAD = [(16, 0), (4, 12), (2, 14), (0, 16)]


def largest_model(memory: int, stage: int, gpus: int) -> int:
    """The largest number of weights whose training state fits into memory
    bytes on each GPU."""
    whole, spread = _WHOLE_AND_SPREAD[stage]
    return memory * gpus // (whole * gpus + spread)


def fewest_gpus(psi: int, memory: int, stage: int) -> int | None:
    """The smallest number of GPUs with memory bytes each on which psi weights can
    be trained, or None."""
    whole, spread = _WHOLE_AND_SPREAD[stage]
    room = memory - whole * psi  # what is left for the part that is spread
    if room < 0 or (room == 0 and spread):
        return None
    return max(1, -(-spread * psi // room)) if spread else 1
