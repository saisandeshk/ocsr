def gemm_intensity(M: int, N: int, K: int, itemsize: int) -> float:
    """Operations per byte of (M, K) @ (K, N)."""
    return 2 * M * N * K / ((M * K + K * N + M * N) * itemsize)


def attainable(intensity: float, peak_flops: float, bandwidth: float) -> float:
    """The operations per second that a layer of this intensity can reach."""
    return float(min(peak_flops, bandwidth * intensity))


def layer_times(
    layers: list[tuple[str, float, float]], peak_flops: float, bandwidth: float
) -> list[tuple[str, str, float]]:
    """For each (name, flops, bytes) the name, what limits it,
    and the seconds it takes."""
    times = []
    for name, flops, size in layers:
        compute, memory = flops / peak_flops, size / bandwidth
        times.append(
            (name, "compute" if compute >= memory else "memory", max(compute, memory))
        )
    return times
