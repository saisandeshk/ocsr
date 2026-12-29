from collections import deque
from heapq import heapify, heappop, heappush
from math import inf


def serve(
    arrivals: list[int],
    service: list[int],
    workers: int,
    backlog: int,
    retries: int = 6,
) -> list[int | None]:
    attempts = [(time, client, 0) for client, time in enumerate(arrivals)]
    heapify(attempts)
    free = [min(arrivals, default=0)] * workers
    queue: deque[int] = deque()
    needed: list[int | None] = [None] * len(arrivals)

    def start(client: int, time: int) -> None:
        end = time + service[client]
        heappush(free, end)
        needed[client] = end - arrivals[client]

    def catch_up(now: float) -> None:
        while queue and free[0] <= now:
            start(queue.popleft(), heappop(free))

    while attempts:
        now, client, tries = heappop(attempts)
        catch_up(now)
        if free[0] <= now:
            heappop(free)
            start(client, now)
        elif len(queue) < backlog:
            queue.append(client)
        elif tries < retries:
            heappush(attempts, (now + 1000 * 2**tries, client, tries + 1))
    catch_up(inf)
    return needed
