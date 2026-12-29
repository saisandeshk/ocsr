def serve(
    arrivals: list[int],
    service: list[int],
    workers: int,
    backlog: int,
    retries: int = 6,
) -> list[int | None]:
    """
    arrivals: when each client tries to connect for the first time, in ms
    service: how long a worker needs for each client, in ms
    backlog: how many clients can wait in the queue
    returns: the time from the first attempt to the end of the request, for each client,
        or None if it gave up after 1 + retries attempts
    """
    ...
