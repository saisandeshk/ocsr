def finish_steps(
    requests: list[tuple[int, int]], slots: int, refill: bool
) -> list[int]:
    """After how many steps the answer to each request is complete.

    requests: pairs (arrival, tokens) in the order of their arrival.
    slots: how many are served at the same time.
    refill: whether a free seat is given away at once, or only when all are free.
    """
    ...
