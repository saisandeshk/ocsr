Kernel = tuple[float, float, float]


def busy(kernels: list[Kernel], begin: float, end: float) -> float:
    """The share of the time from begin to end in which at least
    one kernel (start, end, operations) runs."""
    total, until = 0.0, begin
    for start, stop, _ in sorted(kernels):
        start, stop = max(start, until), min(stop, end)
        if stop > start:
            total += stop - start
            until = stop
    return total / (end - begin)


def used(kernels: list[Kernel], begin: float, end: float, peak: float) -> float:
    """The share of the operations that the chip could have done in this time
    and that the kernels did."""
    done = 0.0
    for start, stop, operations in kernels:
        inside = min(stop, end) - max(start, begin)
        if inside > 0:
            done += operations * inside / (stop - start)
    return done / (peak * (end - begin))
