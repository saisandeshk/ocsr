import numpy as np


def best_actions(P: np.ndarray, costs: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The action with the smallest expected cost and this cost, (N,) each.

    P: (N, K). costs: (K, A).
    """
    ...


def alarm_from(miss: float, false_alarm: float) -> float:
    """The probability of a real case from which on an alarm is cheaper than silence."""
    ...
