import math


def posterior(
    prior: float, hit: float, false_alarm: float, results: list[bool]
) -> float:
    """The probability of being ill after these results, True for a positive one."""
    log_odds = math.log(prior / (1 - prior))
    for positive in results:
        log_odds += math.log(
            hit / false_alarm if positive else (1 - hit) / (1 - false_alarm)
        )
    if log_odds > 0:
        return 1 / (1 + math.exp(-log_odds))
    return math.exp(log_odds) / (1 + math.exp(log_odds))


def positives_needed(prior: float, hit: float, false_alarm: float, sure: float) -> int:
    """How many positive results in a row lead to at least this
    probability of being ill."""
    way = math.log(sure / (1 - sure)) - math.log(prior / (1 - prior))
    return max(0, math.ceil(way / math.log(hit / false_alarm)))
