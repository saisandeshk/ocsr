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
    unread = [prompt for _, prompt, _ in requests]
    times: list[list[float]] = [[] for _ in requests]
    now = 0.0
    while open_ := [
        i for i, (_, _, answer) in enumerate(requests) if len(times[i]) < answer
    ]:
        now = max(now, requests[open_[0]][0])
        here = [i for i in open_ if requests[i][0] <= now]
        writers = [i for i in here if unread[i] == 0]
        used = len(writers)
        for i in here:
            piece = min(unread[i], budget - used)
            if piece:
                used += piece
                unread[i] -= piece
                if unread[i] == 0:
                    writers.append(
                        i
                    )  # the first token comes with the end of the prompt
        now += seconds(used)
        for i in writers:
            times[i].append(now)
    return times
