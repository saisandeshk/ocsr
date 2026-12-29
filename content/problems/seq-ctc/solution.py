from collections import defaultdict
from collections.abc import Sequence
from itertools import groupby

import numpy as np


def collapse(path: Sequence[int]) -> tuple[int, ...]:
    return tuple(int(symbol) for symbol, _ in groupby(path) if symbol != 0)


def log_softmax(scores: np.ndarray) -> np.ndarray:
    shifted = scores - scores.max(axis=1, keepdims=True)
    return shifted - np.log(np.exp(shifted).sum(axis=1, keepdims=True))


def from_the_start(logs: np.ndarray, road: np.ndarray) -> np.ndarray:
    """
    logs: shape (T, R), the log-probability of the symbol at each place of the road
    returns: shape (T, R), the logarithm of the sum over all ways to be there at time t
    """
    ways = np.full(logs.shape, -np.inf)
    ways[0, :2] = logs[0, :2]
    skip = (road[2:] != 0) & (road[2:] != road[:-2])
    for t in range(1, len(logs)):
        before = ways[t - 1]
        now = before.copy()
        now[1:] = np.logaddexp(now[1:], before[:-1])
        now[2:] = np.logaddexp(now[2:], np.where(skip, before[:-2], -np.inf))
        ways[t] = now + logs[t]
    return ways


def ctc_loss(scores: np.ndarray, text: Sequence[int]) -> tuple[float, np.ndarray]:
    road = np.zeros(2 * len(text) + 1, dtype=int)
    road[1::2] = text
    log_y = log_softmax(scores)
    logs = log_y[:, road]
    before = from_the_start(logs, road)
    after = from_the_start(logs[::-1, ::-1], road[::-1])[::-1, ::-1]
    total = np.logaddexp.reduce(before[-1, -2:])
    if total == -np.inf:
        return np.inf, np.zeros_like(log_y)
    share = np.exp(before + after - logs - total)
    gradient = np.exp(log_y)
    np.subtract.at(gradient, (slice(None), road), share)
    return float(-total), gradient


def read(scores: np.ndarray, width: int) -> tuple[int, ...]:
    beginnings = {(): (1.0, 0.0)}
    for row in np.exp(log_softmax(scores)):
        new = defaultdict(lambda: [0.0, 0.0])
        for text, (blank, letter) in beginnings.items():
            new[text][0] += (blank + letter) * row[0]
            for symbol in range(1, len(row)):
                if text and text[-1] == symbol:
                    new[text][1] += letter * row[symbol]
                    new[*text, symbol][1] += blank * row[symbol]
                else:
                    new[*text, symbol][1] += (blank + letter) * row[symbol]
        best = sorted(new, key=lambda text: -sum(new[text]))[:width]
        most = sum(new[best[0]])
        beginnings = {t: (new[t][0] / most, new[t][1] / most) for t in best}
    return next(iter(beginnings))
