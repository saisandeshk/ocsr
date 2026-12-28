def finish_steps(
    requests: list[tuple[int, int]], slots: int, refill: bool
) -> list[int]:
    """After how many steps the answer to each request is complete.

    requests: pairs (arrival, tokens) in the order of their arrival.
    slots: how many are served at the same time.
    refill: whether a free seat is given away at once, or only when all are free.
    """
    done = [0] * len(requests)
    missing: dict[
        int, int
    ] = {}  # the tokens that are left for each request with a seat
    step = waiting = 0  # the next request without a seat
    while missing or waiting < len(requests):
        if not missing:
            step = max(step, requests[waiting][0])
        if refill or not missing:
            while (
                waiting < len(requests)
                and requests[waiting][0] <= step
                and len(missing) < slots
            ):
                missing[waiting] = requests[waiting][1]
                waiting += 1
        step += 1
        for i in list(missing):
            missing[i] -= 1
            if missing[i] == 0:
                done[i] = step
                del missing[i]
    return done
