import math


def _draws(n: int, wanted: int, k: int) -> float:
    """The probability that k of n runs, drawn without putting back,
    are all among the wanted ones."""
    if k > n:
        raise ValueError(f"cannot draw {k} runs from {n}")
    return math.comb(wanted, k) / math.comb(n, k)


def pass_hat_k(n: int, c: int, k: int) -> float:
    """The probability that k runs of a task all succeed, from c successes in n runs."""
    return _draws(n, c, k)


def pass_at_k(n: int, c: int, k: int) -> float:
    """The probability that at least one of k runs succeeds,
    from c successes in n runs."""
    return 1 - _draws(n, n - c, k)


def mean_pass_hat_k(ns: list[int], cs: list[int], k: int) -> float:
    """The mean of pass_hat_k over tasks.

    ns and cs hold the runs and the successes of each task.
    """
    return sum(pass_hat_k(n, c, k) for n, c in zip(ns, cs)) / len(ns)
