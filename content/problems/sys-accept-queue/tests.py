import random
import time

from _load import load_solution

serve = load_solution(__file__).serve


def by_ticks(arrivals, service, workers, backlog, retries):
    """The same rules, one millisecond after the other."""
    n = len(arrivals)
    attempt, tries = list(arrivals), [0] * n
    busy, queue, result = [], [], [None] * n
    for now in range(
        min(arrivals), max(arrivals) + 1000 * 2**retries + sum(service) + 1
    ):
        busy = [end for end in busy if end > now]
        while queue and len(busy) < workers:
            client = queue.pop(0)
            busy.append(now + service[client])
            result[client] = now + service[client] - arrivals[client]
        for client in range(n):
            if attempt[client] != now:
                continue
            if len(busy) < workers:
                busy.append(now + service[client])
                result[client] = now + service[client] - arrivals[client]
            elif len(queue) < backlog:
                queue.append(client)
            elif tries[client] < retries:
                attempt[client] = now + 1000 * 2 ** tries[client]
                tries[client] += 1
    return result


def test_a_free_worker_serves_at_once():
    assert serve([5, 100, 200], [10, 20, 30], workers=1, backlog=0) == [10, 20, 30]
    assert serve([7, 7, 7], [10, 20, 30], workers=3, backlog=0) == [10, 20, 30]
    assert serve([], [], workers=1, backlog=1) == []


def test_clients_wait_in_the_order_of_their_arrival():
    assert serve([0, 1, 2], [10, 10, 10], workers=1, backlog=5) == [10, 19, 28]
    assert serve([2, 1, 0], [10, 10, 10], workers=1, backlog=5) == [28, 19, 10]
    assert serve([0, 0, 0, 0], [10, 30, 5, 5], workers=2, backlog=5) == [10, 30, 15, 20]


def test_a_dropped_client_comes_back_after_a_second():
    assert serve([0, 1, 2], [10, 10, 10], workers=1, backlog=1) == [10, 19, 1010]
    assert serve([0, 3], [10, 10], workers=1, backlog=0) == [10, 1010]


def test_the_waiting_time_doubles_each_time():
    times = serve([0, 0], [8000, 5], workers=1, backlog=0)
    assert times == [8000, 1000 + 2000 + 4000 + 8000 + 5]


def test_after_the_last_attempt_the_client_gives_up():
    assert serve([0, 0], [7000, 5], workers=1, backlog=0, retries=3) == [7000, 7005]
    assert serve([0, 0, 9000], [7001, 5, 1], workers=1, backlog=0, retries=3) == [
        7001,
        None,
        1,
    ]
    assert serve([0, 0], [5, 5], workers=1, backlog=0, retries=0) == [5, None]


def test_a_finished_worker_comes_before_an_attempt():
    assert serve([0, 10], [10, 5], workers=1, backlog=0) == [10, 5]
    assert serve([0, 1, 10], [10, 5, 5], workers=1, backlog=1) == [10, 14, 10]


def test_dropped_clients_can_be_overtaken_and_meet_again():
    times = serve([0, 1, 2, 500], [400, 400, 10, 10], workers=1, backlog=1)
    assert times == [400, 799, 1010, 310]
    times = serve([0] * 4, [10] * 4, workers=1, backlog=1)
    assert times == [10, 20, 1010, 1020]


def test_random_bursts_agree_with_going_through_every_millisecond():
    rng = random.Random(8)
    for _ in range(12):
        n = rng.randint(5, 14)
        arrivals = [rng.randrange(60) for _ in range(n)]
        service = [rng.choice([1, 7, 30, 700]) for _ in range(n)]
        args = (
            arrivals,
            service,
            rng.randint(1, 3),
            rng.randint(0, 3),
            rng.randint(0, 2),
        )
        assert serve(*args) == by_ticks(*args)


def test_fifty_thousand_clients_are_served_quickly():
    n = 50_000
    rng = random.Random(9)
    arrivals = sorted(rng.randrange(n) for _ in range(n))
    begin = time.thread_time()
    times = serve(arrivals, [20] * n, workers=25, backlog=100)
    assert time.thread_time() - begin < 2
    assert all(t is not None for t in times) and min(times) == 20
