import numpy as np


def change(before: np.ndarray, after: np.ndarray) -> tuple[float, float]:
    """How many points of 100 were lost between two answers to the same questions, (n,),
    and the error of this number."""
    n, b, c = len(before), int(np.sum(before & ~after)), int(np.sum(~before & after))
    return 100 * (b - c) / n, 100 / n * float(np.sqrt(b + c - (b - c) ** 2 / n))


def tax(
    before: dict[str, np.ndarray], after: dict[str, np.ndarray]
) -> tuple[float, list[str]]:
    """The mean loss over all tests, and the tests with a loss of more than two errors,
    the largest first."""
    found = {name: change(before[name], after[name]) for name in before}
    worse = [name for name, (loss, error) in found.items() if loss > 2 * error]
    return sum(loss for loss, _ in found.values()) / len(found), sorted(
        worse, key=lambda name: -found[name][0]
    )
