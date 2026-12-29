import heapq
import random
from math import inf

import pytest

from _load import load_solution

mod = load_solution(__file__)
Timer, Sender = mod.Timer, mod.Sender
TEXT = bytes(range(250)) * 200


def begin(pieces=1000, size=10, room=2**20):
    """A sender that has put its first ten segments on the line at the time 0."""
    sender = Sender(TEXT[: pieces * size], size, room)
    assert [seq for seq, _ in sender.send(0.0)] == [size * i for i in range(10)]
    return sender


def run(sender, lost, trip=0.1, late=lambda count: 0.0):
    """A line without chance: lost(count) and late(count) say what happens to each
    segment. No answer gets lost. Returns the bytes, the time, all that was sent."""
    now, sent, line, there, have = 0.0, [], [], 0, {}
    for _ in range(100_000):
        for seq, piece in sender.send(now):
            sent.append((now, seq))
            if not lost(len(sent) - 1):
                at = now + trip + late(len(sent) - 1)
                heapq.heappush(line, (at, len(sent), seq, piece))
        if not line and sender.alarm == inf:
            return b"".join(have[seq] for seq in sorted(have)), now, sent
        if line and line[0][0] <= sender.alarm:
            now, _, seq, piece = heapq.heappop(line)
            have[seq] = piece
            while there in have:
                there += len(have[there])
            sender.hear(now, there, 2**20)
        else:
            now = sender.alarm
            sender.ring(now)
    raise AssertionError("the transfer does not come to an end")


def test_the_timer_follows_the_round_trips():
    timer = Timer()
    assert timer.wait == 1
    timer.measure(0.1)
    assert timer.wait == pytest.approx(0.1 + 4 * 0.05)
    timer.measure(0.14)
    assert timer.wait == pytest.approx(0.105 + 4 * 0.0475)
    timer.measure(0.065)
    assert timer.wait == pytest.approx(0.1 + 4 * 0.045625)


def test_the_timer_doubles_and_knows_its_limits():
    timer = Timer()
    for _ in range(40):
        timer.measure(0.03)
    assert timer.wait == 0.2
    timer.double()
    timer.double()
    assert timer.wait == pytest.approx(0.8)
    for _ in range(10):
        timer.double()
    assert timer.wait == 60
    timer.measure(0.03)
    assert timer.wait == 0.2


def test_ten_segments_go_first_and_each_answer_lets_two_more_go():
    sender = begin()
    assert sender.alarm == 1 and sender.send(0.01) == []
    sender.hear(0.1, 10, 2**20)
    assert sender.window == 11
    assert sender.alarm == pytest.approx(0.1 + 0.3)
    assert sender.send(0.1) == [(100, TEXT[100:110]), (110, TEXT[110:120])]
    sender.hear(0.1, 50, 2**20)
    assert sender.window == 12
    assert [seq for seq, _ in sender.send(0.1)] == [120, 130, 140, 150, 160]


def test_short_data_and_a_last_piece_that_is_shorter():
    sender = Sender(b"abcdefgh", 3, 100)
    assert sender.send(2.0) == [(0, b"abc"), (3, b"def"), (6, b"gh")]
    assert sender.alarm == 3
    sender.hear(2.1, 8, 100)
    assert sender.alarm == inf and sender.send(2.1) == []
    empty = Sender(b"", 3, 100)
    assert empty.send(0.0) == [] and empty.alarm == inf


def test_never_more_than_the_receiver_has_room_for():
    sender = Sender(TEXT, 10, 45)
    assert [seq for seq, _ in sender.send(0.0)] == [0, 10, 20, 30]
    sender.hear(0.1, 20, 60)
    assert [seq for seq, _ in sender.send(0.1)] == [40, 50, 60, 70]
    sender.hear(0.1, 10, 500)
    assert sender.send(0.1) == [], "an old answer says nothing about now"


def test_the_third_repetition_brings_the_missing_segment():
    sender = begin()
    sender.hear(0.1, 10, 2**20)
    sender.send(0.1)
    for new in (120, 130):
        sender.hear(0.1, 10, 2**20)
        assert sender.send(0.1) == [(new, TEXT[new : new + 10])]
    assert sender.window == 11
    sender.hear(0.1, 10, 2**20)
    assert sender.window == 5.5
    assert sender.send(0.1) == [(10, TEXT[10:20])]
    for _ in range(5):
        sender.hear(0.1, 10, 2**20)
        assert sender.send(0.1) == [] and sender.window == 5.5
    sender.hear(0.1, 10, 2**20)
    assert sender.send(0.1) == [(140, TEXT[140:150])]
    sender.hear(0.2, 140, 2**20)
    assert sender.window == pytest.approx(5.5 + 1 / 5.5)
    assert [seq for seq, _ in sender.send(0.2)] == [150, 160, 170, 180]


def test_two_gaps_in_one_window_are_one_loss():
    lost = {3, 7}
    sender = Sender(TEXT[:1000], 10, 2**20)
    got, now, sent = run(sender, lambda count: count in lost)
    assert got == TEXT[:1000] and len(sent) == 102
    again = {seq: now for now, seq in sent[10:] if seq in (30, 70)}
    assert again == pytest.approx({30: 0.1, 70: 0.2}), "it does not take the alarm"
    assert now < 1.4


def test_the_alarm_begins_again_with_one_segment():
    sender = begin()
    sender.ring(1.0)
    assert sender.window == 1 and sender.timer.wait == 2
    assert sender.send(1.0) == [(0, TEXT[:10])] and sender.alarm == 3
    sender.hear(1.1, 30, 2**20)
    assert sender.window == 2, "up to the limit of 5, the window grows quickly"
    assert [seq for seq, _ in sender.send(1.1)] == [30, 40]
    for _ in range(5):
        sender.hear(1.1, 30, 2**20)
        assert sender.send(1.1) == [], "these answer what was sent before the alarm"
    sender.hear(1.2, 100, 2**20)
    assert [seq for seq, _ in sender.send(1.2)] == [100, 110, 120]


def test_a_segment_that_was_sent_twice_measures_nothing():
    sender = begin()
    sender.ring(1.0)
    sender.send(1.0)
    sender.hear(1.02, 10, 2**20)
    assert sender.timer.wait == 2
    sender.hear(1.02, 100, 2**20)
    assert sender.timer.wait == 2, "it may have waited for the gap"
    sender.send(1.02)
    sender.hear(1.12, 110, 2**20)
    assert sender.timer.wait == pytest.approx(0.3)


@pytest.mark.parametrize("seed", range(6))
def test_everything_arrives_whatever_the_line_does(seed):
    rng = random.Random(seed)
    loss, jitter = (0, 0.02, 0.1, 0.3, 0, 0.1)[seed], (0, 0, 0, 0, 0.05, 0.2)[seed]
    size = (100, 77, 100, 10, 33, 64)[seed]
    data = TEXT[:10_000] if size > 10 else TEXT[:1000]
    chances = [rng.random() for _ in range(100_000)]
    sender = Sender(data, size, 5000)
    got, _, sent = run(
        sender,
        lambda count: chances[count] < loss,
        late=lambda count: chances[-count] * jitter,
    )
    assert got == data
    assert len(sent) < 3 * (len(data) // size + 1)
    assert (
        mod.transfer(Sender(data, size, 5000), loss / 2, 0.05, jitter, seed)[0] == data
    )


def test_the_speed_follows_from_the_loss():
    data = bytes(120_000)
    for every, right in ((400, 24.5), (100, 12.2)):
        rng = random.Random(every)
        chances = [rng.random() < 1 / every for _ in range(200_000)]
        _, now, sent = run(Sender(data, 10, 2**20), chances.__getitem__)
        assert len(sent) < 12_000 * (1 + 4 / every)
        half = sent[len(sent) // 2 :]
        speed = len(half) / (now - half[0][0]) * 0.1
        assert 0.75 * right < speed < 1.3 * right, "segments per round trip"
