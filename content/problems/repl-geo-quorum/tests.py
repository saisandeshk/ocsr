import random
from itertools import combinations

import pytest

from _load import load_solution

mod = load_solution(__file__)
commit_time, write_time, best = mod.commit_time, mod.write_time, mod.best


def table(rows, names="abcdefg"):
    return {a: dict(zip(names, row)) for a, row in zip(names, rows)}


LINE = table([[abs(i - j) * 10 + (i == j) for j in range(5)] for i in range(5)])


def test_the_nearest_ones_make_the_majority():
    rtt = table(
        [
            [1, 40, 10, 30, 20],
            [40, 1, 9, 9, 9],
            [10, 9, 1, 9, 9],
            [30, 9, 9, 1, 9],
            [20, 9, 9, 9, 1],
        ]
    )
    assert commit_time(rtt, "a", "abcde") == 20
    assert commit_time(rtt, "a", "abc") == 10
    assert commit_time(rtt, "a", "ab") == 40
    assert commit_time(rtt, "a", "abde") == 30
    assert commit_time(rtt, "a", "a") == 0
    assert commit_time(rtt, "a", "abcde", "ce") == 40
    assert commit_time(rtt, "a", "abcde", "cde") == float("inf")


def test_the_users_count_by_their_number():
    users = {"a": 3, "e": 1}
    # To b and back: 10 for three of them and 30 for one. The next copy is 10 away.
    assert write_time(LINE, users, "b", "abc") == pytest.approx((3 * 10 + 30) / 4 + 10)
    assert write_time(LINE, {"b": 7}, "b", "b") == 1


def test_the_leader_with_the_smallest_mean():
    assert best(LINE, {"a": 1, "c": 1}, "abc") == ("b", 20)
    leader, time = best(LINE, {"a": 5, "e": 5, "c": 1}, "ace")
    assert leader == "c" and time == pytest.approx((5 * 20 + 5 * 20 + 1) / 11 + 20)


def test_a_lost_copy_makes_the_others_wait():
    users = {"a": 1}
    assert best(LINE, users, "abe") == ("a", 11)
    # Without b, a waits for e. The majority is still two of three.
    assert best(LINE, users, "abe", ["b"]) == ("a", 41)
    leader, time = best(LINE, users, "abe", "a")
    assert leader == "b" and time == 10 + 30


def test_without_a_majority_nothing_goes():
    users = {"a": 1}
    assert best(LINE, users, "abc", "ab") is None
    assert best(LINE, users, "abcd", "ab") is None
    assert best(LINE, users, "abcde", "ab") is not None
    assert best(LINE, users, "ab", "b") is None
    assert best(LINE, users, "a") == ("a", 1)


def test_lost_regions_without_a_copy_do_not_matter():
    assert best(LINE, {"d": 1}, "abc", ["d", "e"]) == best(LINE, {"d": 1}, "abc")


def test_a_far_copy_costs_nothing_on_a_good_day():
    rtt = table([[1, 5, 300], [5, 1, 300], [300, 300, 1]])
    assert best(rtt, {"a": 1}, "abc")[1] == 6
    assert best(rtt, {"a": 1}, "abc", "b")[1] == 301


def simulated(rtt, users, copies, lost):
    """Counts the answers one after the other for each possible leader."""
    result = None
    for leader in copies:
        if leader in lost:
            continue
        answers = sorted(
            (rtt[leader][c] if c != leader else 0) for c in copies if c not in lost
        )
        have, done = 0, None
        for t in answers:
            have += 1
            if have * 2 > len(copies):
                done = t
                break
        if done is None:
            continue
        all_ = [rtt[u][leader] for u, n in users.items() for _ in range(n)]
        mean = sum(all_) / len(all_) + done
        if result is None or mean < result[1] - 1e-9:
            result = leader, mean
    return result


def test_random_worlds_against_counting_answers():
    rng = random.Random(3)
    for _ in range(200):
        points = [(rng.random(), rng.random()) for _ in range(6)]
        rtt = table(
            [[1 + 100 * abs(complex(*p) - complex(*q)) for q in points] for p in points]
        )
        users = {c: rng.randint(1, 9) for c in rng.sample("abcdef", 3)}
        copies = rng.sample("abcdef", rng.randint(1, 6))
        lost = rng.sample("abcdef", rng.randint(0, 3))
        got, want = best(rtt, users, copies, lost), simulated(rtt, users, copies, lost)
        assert (got is None) == (want is None)
        if want:
            assert got[1] == pytest.approx(want[1]) and got[0] == want[0]


def test_the_best_of_all_choices_is_found_with_it():
    rng = random.Random(5)
    rtt = table([[1 + abs(i - j) * 7 for j in range(7)] for i in range(7)])
    users = {c: rng.randint(1, 5) for c in "abcdefg"}
    times = {
        copies: best(rtt, users, copies)[1] for copies in combinations("abcdefg", 3)
    }
    fastest = min(times, key=times.get)
    leader = best(rtt, users, fastest)[0]
    assert write_time(rtt, users, leader, fastest) == pytest.approx(min(times.values()))
