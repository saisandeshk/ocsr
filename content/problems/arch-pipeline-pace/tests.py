import random
import time

import pytest

from _load import load_solution

mod = load_solution(__file__)
leave = mod.leave


def watched(times, room):
    """The same, watched step by step with a clock. All times are whole and positive."""
    steps = len(times[0])
    result = [[None] * steps for _ in times]
    waiting = [list(range(len(times)))] + [[] for _ in room]
    at_work = [None] * steps
    now = 0
    while result[-1][-1] is None:
        moved = True
        while moved:
            moved = False
            for j in reversed(range(steps)):
                if at_work[j] and at_work[j][1] <= now:
                    piece = at_work[j][0]
                    last = j == steps - 1
                    if last or len(waiting[j + 1]) < room[j] or at_work[j + 1] is None:
                        at_work[j], result[piece][j], moved = None, now, True
                        if not last:
                            waiting[j + 1].append(piece)
                if at_work[j] is None and waiting[j]:
                    piece = waiting[j].pop(0)
                    at_work[j], moved = (piece, now + times[piece][j]), True
        now += 1
    return result


def test_a_single_step_works_one_after_the_other():
    assert leave([[2], [3], [1]], []) == [[2], [5], [6]]
    assert leave([], [4]) == []


def test_a_single_piece_goes_straight_through():
    assert leave([[2, 3, 4]], [0, 0]) == [[2, 5, 9]]


def test_without_room_the_first_worker_has_to_hold_the_piece():
    # The second piece is finished at 2, but the next worker is busy until 6.
    assert leave([[1, 5], [1, 1]], [0]) == [[1, 6], [6, 7]]
    assert leave([[1, 5], [1, 1]], [1]) == [[1, 6], [2, 7]]


def test_a_full_room_is_felt_through_several_steps():
    times = [[1, 1, 9]] * 5
    assert [own[0] for own in leave(times, [0, 0])] == [1, 2, 11, 20, 29]
    assert [own[0] for own in leave(times, [1, 1])] == [1, 2, 3, 4, 11]


def test_random_pipelines_against_a_clock():
    rng = random.Random(1)
    for _ in range(150):
        steps = rng.randint(1, 4)
        times = [
            [rng.randint(1, 6) for _ in range(steps)] for _ in range(rng.randint(1, 9))
        ]
        room = [rng.randint(0, 3) for _ in range(steps - 1)]
        assert leave(times, room) == watched(times, room)


def test_steps_without_work():
    assert leave([[0, 2], [0, 2], [0, 0]], [0]) == [[0, 2], [2, 4], [4, 4]]


def test_the_pace_of_two_varying_steps():
    rng = random.Random(3)
    times = [[rng.expovariate(1), rng.expovariate(1)] for _ in range(40_000)]
    began = time.thread_time()
    for places in (0, 2, 7):
        pace = len(times) / leave(times, [places])[-1][-1]
        assert pace == pytest.approx((places + 2) / (places + 3), abs=0.02)
    assert time.thread_time() - began < 1
