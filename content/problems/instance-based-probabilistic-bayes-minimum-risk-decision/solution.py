import numpy as np


def best_actions(P: np.ndarray, costs: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The action with the smallest expected cost and this cost, (N,) each.

    P: (N, K). costs: (K, A).
    """
    risks = P @ costs
    return risks.argmin(axis=1), risks.min(axis=1)


def alarm_from(miss: float, false_alarm: float) -> float:
    """The probability of a real case from which on an alarm is cheaper than silence."""
    return false_alarm / (false_alarm + miss)
