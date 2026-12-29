import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
Clock = mod.Clock


class Wall:
    def __init__(self, time):
        self.time, self.reads = time, 0

    def __call__(self):
        self.reads += 1
        return self.time


def test_the_counter_helps_while_the_time_stands_still():
    wall = Wall(50)
    clock = Clock(wall, 10)
    assert [clock.now() for _ in range(3)] == [(50, 0), (50, 1), (50, 2)]
    wall.time = 51
    assert clock.now() == (51, 0) and clock.now() == (51, 1)
    assert wall.reads == 5


def test_a_clock_that_is_set_back():
    wall = Wall(50)
    clock = Clock(wall, 10)
    clock.now()
    wall.time = 20
    assert clock.now() == (50, 1) and clock.now() == (50, 2)


def test_a_message_from_a_machine_that_is_ahead():
    clock = Clock(Wall(50), 10)
    clock.now()
    assert clock.seen((55, 7)) == (55, 8)
    assert clock.now() == (55, 9)


def test_a_message_from_the_past_changes_only_the_counter():
    clock = Clock(Wall(50), 10)
    assert clock.now() == (50, 0)
    assert clock.seen((40, 99)) == (50, 1)
    assert Clock(Wall(50), 10).seen((40, 99)) == (50, 0)


def test_equal_times_take_the_larger_counter():
    clock = Clock(Wall(50), 10)
    clock.now()
    assert clock.seen((50, 6)) == (50, 7)
    assert clock.seen((50, 2)) == (50, 8)


def test_a_stamp_from_the_far_future_is_refused():
    wall = Wall(50)
    clock = Clock(wall, 10)
    clock.now()
    with pytest.raises(ValueError):
        clock.seen((61, 0))
    assert clock.now() == (50, 1)
    assert clock.seen((60, 0)) == (60, 1)
    # The limit counts from the clock of the machine, not from the last stamp.
    with pytest.raises(ValueError):
        clock.seen((61, 0))


def test_a_random_conversation_against_the_true_past():
    rng = random.Random(5)
    for _ in range(20):
        true = 1000
        off = [rng.randrange(-8, 9) for _ in range(4)]
        clocks = [Clock(lambda i=i: true + off[i], 100) for i in range(4)]
        events, latest, mail = [], [None] * 4, []
        for _ in range(200):
            true += rng.choice([0, 0, 0, 1, 3])
            i = rng.randrange(4)
            causes = [latest[i]] if latest[i] is not None else []
            if mail and rng.random() < 0.5:
                sent = mail.pop(rng.randrange(len(mail)))
                causes.append(sent)
                stamp = clocks[i].seen(events[sent][0])
            else:
                stamp = clocks[i].now()
                mail.append(len(events))
            # The time is the largest clock reading in the whole past of the event.
            time = max([true + off[i]] + [events[c][1] for c in causes])
            assert all(events[c][0] < stamp for c in causes)
            assert stamp[0] == time and abs(time - true) <= 8
            same = [events[c][0][1] for c in causes if events[c][1] == time]
            assert stamp[1] == (max(same) + 1 if same else 0)
            latest[i] = len(events)
            events.append((stamp, time))
