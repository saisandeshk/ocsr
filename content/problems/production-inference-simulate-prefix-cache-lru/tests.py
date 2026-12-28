import random
from functools import cache

from _load import load_solution

_module = load_solution(__file__)
lru_hits = _module.lru_hits
best_hits = _module.best_hits


def by_ages(requests, capacity):
    """LRU with a clock for every name."""
    last, hits = {}, 0
    for now, name in enumerate(requests):
        if name in last:
            hits += 1
        elif len(last) == capacity:
            del last[min(last, key=last.get)]
        last[name] = now
    return hits


def by_trying(requests, capacity):
    """The most hits over all ways to choose whom to throw out."""

    @cache
    def most(i, stored):
        if i == len(requests):
            return 0
        name = requests[i]
        if name in stored:
            return 1 + most(i + 1, stored)
        if len(stored) < capacity:
            return most(i + 1, stored | {name})
        return max(most(i + 1, stored - {out} | {name}) for out in stored)

    return most(0, frozenset())


def test_with_room_for_all_only_the_first_use_misses():
    assert lru_hits(list("abcabcab"), 3) == 5 and best_hits(list("abcabcab"), 3) == 5


def test_nothing_is_ever_asked_for_twice():
    assert lru_hits(list("abcdef"), 2) == 0 and best_hits(list("abcdef"), 2) == 0
    assert lru_hits([], 2) == 0 and best_hits([], 2) == 0


def test_room_for_a_single_entry():
    assert lru_hits(list("aabba"), 1) == 2 and best_hits(list("aabba"), 1) == 2


def test_a_hit_makes_an_entry_young_again():
    # At c, the oldest use is that of b. The a is still there at the end.
    assert lru_hits(list("abaca"), 2) == 2
    # Here it is a that was used the longest ago.
    assert lru_hits(list("abbca"), 2) == 1


def test_looking_ahead_keeps_what_is_needed_soon():
    # At c, the a is needed at the end and the b at once.
    assert best_hits(list("abcba"), 2) == 1
    assert best_hits(list("abcab"), 2) == 1
    assert lru_hits(list("abcab"), 2) == 0


def test_what_is_never_used_again_goes_first():
    assert best_hits(list("xabcabcabc"), 4) == 6
    assert best_hits(list("abxabyabzab"), 3) == 6


def test_prompts_in_turn_defeat_lru():
    requests = [str(i % 10) for i in range(200)]
    assert lru_hits(requests, 9) == 0
    assert best_hits(requests, 9) > 160


def test_random_requests_against_a_clock_and_against_all_plans():
    rng = random.Random(0)
    for _ in range(150):
        requests = [rng.choice("abcdef") for _ in range(rng.randint(1, 14))]
        capacity = rng.randint(1, 4)
        assert lru_hits(requests, capacity) == by_ages(requests, capacity)
        assert best_hits(requests, capacity) == by_trying(tuple(requests), capacity)


def test_the_list_of_requests_is_left_as_it_was():
    requests = list("abcabc")
    lru_hits(requests, 2)
    best_hits(requests, 2)
    assert requests == list("abcabc")
