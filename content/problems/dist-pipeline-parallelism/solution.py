Pass = tuple[str, int]


def schedule(stages: int, micro: int) -> list[list[Pass]]:
    """The passes of each stage in order: ("F", i) and ("B", i)
    for the micro-batch i."""
    out = []
    for stage in range(stages):
        warmup = min(stages - stage - 1, micro)
        passes = [("F", i) for i in range(warmup)]
        for k in range(micro - warmup):
            passes += [("F", warmup + k), ("B", k)]
        passes += [("B", i) for i in range(micro - warmup, micro)]
        out.append(passes)
    return out


def most_kept(passes: list[Pass]) -> int:
    """The largest number of micro-batches whose activations are in memory
    at the same time."""
    kept = most = 0
    for kind, _ in passes:
        kept += (
            1 if kind == "F" else -1
        )  # a backward pass frees its activations when it is over
        most = max(most, kept)
    return most
