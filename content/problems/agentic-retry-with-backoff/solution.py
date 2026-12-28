import random
from collections.abc import Callable


def retry(
    work: Callable[[], object],
    tries: int,
    base: float,
    cap: float,
    sleep: Callable[[float], object],
    rng: random.Random,
) -> object:
    """The result of work(), which is called up to `tries` times while it fails
    with a ConnectionError or TimeoutError.

    After failure k = 0, 1, … it sleeps for a random time from 0
    to min(cap, base * 2**k).
    """
    for k in range(tries):
        try:
            return work()
        except (ConnectionError, TimeoutError):
            if k == tries - 1:
                raise
        sleep(rng.uniform(0, min(cap, base * 2**k)))
