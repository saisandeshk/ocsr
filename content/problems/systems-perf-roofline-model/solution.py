def add_vectors(n: int) -> tuple[int, int]:
    """Operations and bytes for the sum of two vectors with n numbers of 4 bytes."""
    return n, 3 * n * 4


def multiply_matrices(n: int) -> tuple[int, int]:
    """Operations and bytes for the product of two n x n matrices
    with numbers of 4 bytes."""
    return 2 * n**3, 3 * n**2 * 4


def seconds(load: tuple[int, int], peak: float, bandwidth: float) -> float:
    """The time for (operations, bytes) if both go on at once,
    on a card with this peak and this bandwidth."""
    operations, moved = load
    return max(operations / peak, moved / bandwidth)


def share_of_peak(load: tuple[int, int], peak: float, bandwidth: float) -> float:
    """The share of the arithmetic that is used in this time, from 0 to 1."""
    return load[0] / peak / seconds(load, peak, bandwidth)
