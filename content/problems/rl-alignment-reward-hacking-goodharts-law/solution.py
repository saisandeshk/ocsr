import numpy as np

from _load import load_solution

best_of_n = load_solution("rl-alignment-best-of-n-sampling").best_of_n


def shown(proxy: np.ndarray, true: np.ndarray, n: int) -> tuple[float, float]:
    """The expected proxy and the expected true reward of the best of n answers,
    chosen by the proxy."""
    pool = np.full(len(proxy), 1 / len(proxy))
    chances = best_of_n(pool, proxy, n)
    return float(chances @ proxy), float(chances @ true)


def where_to_stop(proxy: np.ndarray, true: np.ndarray, sizes: list[int]) -> int:
    """The n among sizes whose choice people like best."""
    return max(sizes, key=lambda n: shown(proxy, true, n)[1])
