import math


def canary(bad_old: int, n_old: int, bad_new: int, n_new: int, margin: float) -> str:
    """ "go", "back" or "wait", from the bad answers and the requests of the old
    and the new model."""
    if not n_old or not n_new:
        return "wait"
    p_old, p_new = (bad_old + 1) / (n_old + 2), (bad_new + 1) / (n_new + 2)
    reach = 1.96 * math.sqrt(
        p_old * (1 - p_old) / (n_old + 2) + p_new * (1 - p_new) / (n_new + 2)
    )
    if p_new - p_old + reach < margin:
        return "go"
    return "back" if p_new - p_old - reach > 0 else "wait"
