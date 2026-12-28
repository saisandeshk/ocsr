import numpy as np


def lag_table(y: np.ndarray, lags: list[int], ahead: int = 1) -> np.ndarray:
    """The values of the series so many steps before, (T, number of lags),
    with nan before the beginning. y: (T,).

    ahead: how many steps before t the forecast for t is made.
    Lags that are not known by then are refused.
    """
    ...
