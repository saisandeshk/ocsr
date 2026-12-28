Kernel = tuple[float, float, float]


def busy(kernels: list[Kernel], begin: float, end: float) -> float:
    """The share of the time from begin to end in which at least
    one kernel (start, end, operations) runs."""
    ...


def used(kernels: list[Kernel], begin: float, end: float, peak: float) -> float:
    """The share of the operations that the chip could have done in this time
    and that the kernels did."""
    ...
