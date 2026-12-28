import math


def pass_hat_k(n: int, c: int, k: int) -> float:
    """The probability that k runs of a task all succeed, from c successes in n runs."""
    ...


def pass_at_k(n: int, c: int, k: int) -> float:
    """The probability that at least one of k runs succeeds,
    from c successes in n runs."""
    ...


def mean_pass_hat_k(ns: list[int], cs: list[int], k: int) -> float:
    """The mean of pass_hat_k over tasks.

    ns and cs hold the runs and the successes of each task.
    """
    ...
