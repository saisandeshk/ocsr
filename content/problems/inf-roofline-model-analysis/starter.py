def gemm_intensity(M: int, N: int, K: int, itemsize: int) -> float:
    """Operations per byte of (M, K) @ (K, N)."""
    ...


def attainable(intensity: float, peak_flops: float, bandwidth: float) -> float:
    """The operations per second that a layer of this intensity can reach."""
    ...


def layer_times(
    layers: list[tuple[str, float, float]], peak_flops: float, bandwidth: float
) -> list[tuple[str, str, float]]:
    """For each (name, flops, bytes) the name, what limits it,
    and the seconds it takes."""
    ...
