def offset(
    sent: float, received: float, answered: float, arrived: float
) -> tuple[float, float]:
    """How far the own clock is behind the other one, and the largest possible error."""
    shift = ((received - sent) + (answered - arrived)) / 2
    return shift, ((arrived - sent) - (answered - received)) / 2


def best(samples: list[tuple[float, float, float, float]]) -> tuple[float, float]:
    """The result with the smallest error of several questions to one server."""
    return min((offset(*sample) for sample in samples), key=lambda pair: pair[1])


def agree(answers: list[tuple[float, float]]) -> tuple[float, float, int]:
    """The interval that lies in as many of the ranges as possible, and their number."""
    events = [(shift - error, 0) for shift, error in answers]
    events += [(shift + error, 1) for shift, error in answers]
    events.sort()
    count, result = 0, (0.0, 0.0, 0)
    for (place, is_end), (following, _) in zip(events, events[1:]):
        count += -1 if is_end else 1
        if count > result[2]:
            result = place, following, count
    return result
