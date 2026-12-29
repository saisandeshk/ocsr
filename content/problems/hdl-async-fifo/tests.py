import random

from _load import load_solution

mod = load_solution(__file__)
to_gray, from_gray, AsyncFifo = mod.to_gray, mod.from_gray, mod.AsyncFifo


class Quick:
    """Wires on which the new number is always there in time."""

    def __init__(self):
        self.sent, self.caught = [0], 0

    def drive(self, number):
        self.sent.append(number)

    def catch(self):
        self.caught += 1
        return self.sent[-1]


class Late(Quick):
    """Wires on which a change is always missed once."""

    def __init__(self):
        super().__init__()
        self.old = 0

    def drive(self, number):
        self.old = self.sent[-1]
        super().drive(number)

    def catch(self):
        got, self.old = self.old, self.sent[-1]
        return got


class Mixed(Late):
    """Wires on which each changed bit is there in time or not."""

    def __init__(self, seed):
        super().__init__()
        self.rng = random.Random(seed)

    def catch(self):
        old, new = super().catch(), self.sent[-1]
        return old ^ (old ^ new) & self.rng.getrandbits(32)


def quick(depth):
    a, b = Quick(), Quick()
    return AsyncFifo(depth, a, b), a, b


def test_the_first_gray_codes_are_known():
    assert [to_gray(n) for n in range(8)] == [0, 1, 3, 2, 6, 7, 5, 4]


def test_neighbors_differ_in_one_bit_around_the_whole_circle():
    for size in (2, 4, 16, 256):
        codes = [to_gray(n) for n in range(size)]
        assert sorted(codes) == list(range(size))
        for a, b in zip(codes, codes[1:] + codes[:1]):
            assert (a ^ b).bit_count() == 1


def test_the_way_back_gives_the_number_again():
    assert [from_gray(to_gray(n)) for n in range(1000)] == list(range(1000))
    big = 2**60 + 12345
    assert from_gray(to_gray(big)) == big


def test_a_word_is_seen_two_ticks_later():
    fifo, _, _ = quick(4)
    assert fifo.write_tick("a") is True
    assert [fifo.read_tick() for _ in range(4)] == [None, None, "a", None]


def test_the_reader_can_look_without_taking():
    fifo, _, _ = quick(4)
    fifo.write_tick("a")
    assert [fifo.read_tick(pop=False) for _ in range(5)] == [None] * 5
    assert fifo.read_tick() == "a" and fifo.read_tick() is None


def test_every_place_is_used_and_then_no_word_is_taken():
    for depth in (2, 4, 8):
        fifo, _, _ = quick(depth)
        stored = [fifo.write_tick(i) for i in range(depth + 3)]
        assert stored == [True] * depth + [False] * 3


def test_the_writer_learns_of_free_room_two_ticks_later():
    fifo, _, _ = quick(2)
    fifo.write_tick("a"), fifo.write_tick("b")
    assert [fifo.read_tick() for _ in range(3)] == [None, None, "a"]
    assert [fifo.write_tick("c") for _ in range(4)] == [False, False, True, False]
    assert [fifo.read_tick() for _ in range(4)] == ["b", None, "c", None]


def test_each_side_counts_with_what_it_has_seen():
    fifo, _, _ = quick(4)
    assert (fifo.available(), fifo.room()) == (0, 4)
    for word in "abc":
        fifo.write_tick(word)
    assert (fifo.available(), fifo.room()) == (0, 1)
    fifo.read_tick(), fifo.read_tick()
    assert (fifo.available(), fifo.room()) == (3, 1)
    fifo.read_tick(), fifo.read_tick()
    assert (fifo.available(), fifo.room()) == (1, 1)
    fifo.write_tick(), fifo.write_tick()
    assert (fifo.available(), fifo.room()) == (1, 3)


def test_only_one_bit_changes_on_the_wires_at_a_time():
    fifo, there, back = quick(4)
    rng = random.Random(0)
    for i in range(500):
        fifo.write_tick(i) if rng.random() < 0.5 else fifo.read_tick()
    for wires in (there, back):
        assert set(wires.sent) == set(range(8))
        steps = {(a ^ b).bit_count() for a, b in zip(wires.sent, wires.sent[1:])}
        assert steps == {0, 1}


def test_each_tick_drives_and_catches_once():
    fifo, there, back = quick(4)
    for _ in range(3):
        fifo.write_tick()
    for _ in range(5):
        fifo.read_tick(pop=False)
    assert (len(there.sent), there.caught) == (4, 5)
    assert (len(back.sent), back.caught) == (6, 3)


def deliver(fifo, count, seed, writer):
    """Sends 0, 1, 2, ... while the two clocks tick in any order."""
    rng, sent, got = random.Random(seed), 0, []
    for _ in range(60 * count):
        if rng.random() < writer:
            sent += fifo.write_tick(sent if sent < count else None)
        elif (word := fifo.read_tick(pop=rng.random() < 0.9)) is not None:
            got.append(word)
    return got


def test_neither_side_is_ever_promised_too_much():
    for seed, writer in enumerate((0.2, 0.5, 0.8)):
        fifo, rng = AsyncFifo(8, Mixed(seed), Mixed(seed + 9)), random.Random(seed)
        inside, most = 0, 0
        for _ in range(4000):
            if rng.random() < writer:
                inside += fifo.write_tick("word")
            else:
                inside -= fifo.read_tick(pop=rng.random() < 0.7) is not None
            assert 0 <= fifo.available() <= inside and 0 <= fifo.room() <= 8 - inside
            most = max(most, fifo.available())
        assert most > 1


def test_no_word_is_lost_when_the_wires_are_late():
    for writer in (0.2, 0.5, 0.8):
        fifo = AsyncFifo(4, Late(), Late())
        assert deliver(fifo, 300, seed=1, writer=writer) == list(range(300))


def test_no_word_is_lost_when_the_bits_come_mixed():
    for seed, writer in enumerate((0.15, 0.5, 0.85)):
        for depth in (2, 8):
            fifo = AsyncFifo(depth, Mixed(seed), Mixed(seed + 9))
            assert deliver(fifo, 300, seed, writer) == list(range(300))
