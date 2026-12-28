import random

from _load import load_solution

serve = load_solution(__file__).serve


def ten(n):
    return 10


def test_a_single_request_waits_in_vain():
    assert serve([3], 4, 5, ten) == [(8, 18, 1)]


def test_a_full_batch_does_not_wait_any_longer():
    assert serve([0, 1, 2], 3, 50, ten) == [(2, 12, 3)]


def test_the_patience_of_the_first_request_counts():
    # The first one waits until 4, and the one at 5 opens the next batch.
    assert serve([0, 3, 5], 8, 4, lambda n: 1) == [(4, 5, 2), (9, 10, 1)]


def test_a_request_that_comes_exactly_at_the_start_belongs_to_it():
    assert serve([0, 4], 8, 4, ten) == [(4, 14, 2)]
    assert serve([0, 4.5], 8, 4, ten) == [(4, 14, 1), (14, 24, 1)]


def test_while_the_gpu_is_busy_more_requests_join():
    # The second batch may start at 3, but the GPU is busy until 11.
    # By then, two more have come.
    assert serve([0, 2, 5, 11, 12], 4, 1, ten) == [(1, 11, 1), (11, 21, 3), (21, 31, 1)]


def test_no_more_than_fit_into_a_batch():
    assert serve([0, 0, 0, 0, 0], 2, 0, ten) == [(0, 10, 2), (10, 20, 2), (20, 30, 1)]


def test_the_time_of_a_batch_depends_on_its_size():
    assert serve([0, 0, 0], 2, 0, lambda n: 3 + n) == [(0, 5, 2), (5, 9, 1)]


def test_without_requests_nothing_happens():
    assert serve([], 4, 1, ten) == []


def test_random_loads_against_a_clock():
    rng = random.Random(0)
    for _ in range(200):
        arrivals = sorted(rng.randint(0, 40) for _ in range(rng.randint(1, 12)))
        max_batch, max_wait, base = (
            rng.randint(1, 5),
            rng.randint(0, 8),
            rng.randint(1, 9),
        )
        want, queue, coming, busy = [], [], list(arrivals), 0
        now = 0
        while queue or coming:
            while coming and coming[0] <= now:
                queue.append(coming.pop(0))
            if (
                queue
                and now >= busy
                and (len(queue) >= max_batch or now - queue[0] >= max_wait)
            ):
                size = min(len(queue), max_batch)
                queue, busy = queue[size:], now + base + size
                want.append((now, busy, size))
            else:
                now += 1
        assert serve(arrivals, max_batch, max_wait, lambda n: base + n) == want


def test_the_list_of_arrivals_is_left_as_it_was():
    arrivals = [0, 1, 7]
    serve(arrivals, 2, 1, ten)
    assert arrivals == [0, 1, 7]
