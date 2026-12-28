from collections.abc import Callable


def stream_times(
    requests: list[tuple[float, int, int]], budget: int, seconds: Callable[[int], float]
) -> list[list[float]]:
    """The times at which the tokens of each answer appear.

    requests: (arrival, tokens of the prompt, tokens of the answer),
    in the order of arrival.
    budget: how many tokens a step may have.
    seconds: how long a step with so many tokens lasts.
    """
    ...
