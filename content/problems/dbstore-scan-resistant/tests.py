import random
from collections import OrderedDict

from _load import load_solution

hits = load_solution(__file__).hits


def count(requests, frames, *rest):
    return sum(hits(requests, frames, *rest))


def plain_lru(requests, frames):
    memory, found = OrderedDict(), []
    for page in requests:
        found.append(page in memory)
        memory[page] = True
        memory.move_to_end(page)
        if len(memory) > frames:
            memory.popitem(last=False)
    return found


def by_history(requests, frames, k, together):
    """The rules once more: everything is read from the list of requests each time."""

    def state(page, now):
        times = [t for t in range(now) if requests[t] == page]
        begins = [
            t for i, t in enumerate(times) if not i or t - times[i - 1] > together
        ]
        return (len(begins) >= k, begins[-k] if len(begins) >= k else 0, times[-1])

    memory, found = [], []
    for now, page in enumerate(requests):
        found.append(page in memory)
        if page in memory:
            continue
        if len(memory) == frames:
            memory.remove(min(memory, key=lambda p: state(p, now)))
        memory.append(page)
    return found


def test_a_page_is_there_when_it_comes_again():
    assert hits([1, 1, 2, 1, 2], 2) == [False, True, False, True, True]
    assert hits([], 3) == [] and hits([5], 1, 2) == [False]


def test_with_k_one_this_is_lru():
    rng = random.Random(0)
    for _ in range(30):
        requests = [rng.randrange(8) for _ in range(60)]
        frames = rng.randint(1, 6)
        assert hits(requests, frames) == plain_lru(requests, frames)


def test_a_page_with_one_use_goes_first():
    # 1 and 2 were used twice, 3 once. LRU would remove 1.
    requests = [1, 2, 1, 2, 3, 4, 1, 2]
    assert hits(requests, 3, 2)[-2:] == [True, True]
    assert hits(requests, 3, 1)[-2:] == [False, False]


def test_the_second_last_use_decides_and_not_the_last():
    # Second last uses: page 1 at 0, page 2 at 1, though 1 was used last.
    requests = [1, 2, 2, 1, 3, 2, 1]
    assert hits(requests, 2, 2) == [False, False, True, True, False, True, False]


def test_among_pages_with_one_use_the_oldest_goes():
    assert hits([1, 2, 3, 2], 2, 2)[-1] is True
    assert hits([1, 2, 3, 1], 2, 2)[-1] is False


def test_old_uses_are_remembered_after_a_page_has_gone():
    # 1 is pushed out after its first use. When it comes back, this is its second one.
    requests = [1, 2, 3, 1, 4, 5, 1]
    assert hits(requests, 2, 2) == [False] * 6 + [True]


def test_requests_in_a_row_are_one_use():
    # Page 3 is asked for three times in a row, and still has a single use.
    requests = [1, 2, 9, 1, 2, 3, 3, 3, 4, 1, 2]
    assert hits(requests, 3, 2, 1)[-2:] == [True, True]
    assert sum(hits(requests, 3, 2, 0)[-2:]) == 1


def test_a_pause_that_is_just_long_enough():
    # With together=2, a pause of 2 belongs to the use, and one of 3 does not.
    base = [7, 7, 8, 8, 8, 8]
    near = [1, 5, 1, *base, 2, 3, 1]
    far = [1, 5, 6, 1, *base, 2, 3, 1]
    assert hits(near, 4, 2, 2) == by_history(near, 4, 2, 2)
    assert hits(far, 4, 2, 2) == by_history(far, 4, 2, 2)
    assert hits(near, 3, 2, 2)[-1] is False and hits(far, 3, 2, 2)[-1] is True


def test_random_requests_agree_with_the_rules_read_slowly():
    rng = random.Random(1)
    for _ in range(80):
        requests = [min(rng.randrange(9), rng.randrange(9)) for _ in range(50)]
        frames, k, together = rng.randint(1, 5), rng.randint(1, 3), rng.randint(0, 4)
        want = by_history(requests, frames, k, together)
        assert hits(requests, frames, k, together) == want


def test_a_table_that_is_read_again_and_again():
    # One page more than there are frames: LRU never finds anything.
    requests = [*range(11)] * 20
    assert count(requests, 10) == 0 and count(requests, 11) == 11 * 19


def test_a_scan_leaves_the_popular_pages_alone():
    rng = random.Random(2)
    popular = [rng.randrange(50) for _ in range(3000)]
    requests = [*popular, *range(100, 1100), *popular]
    before = list(requests)
    after = slice(4000, 4100)
    assert sum(hits(requests, 60, 2)[after]) == 100
    assert sum(hits(requests, 60, 1)[after]) < 70
    assert requests == before
