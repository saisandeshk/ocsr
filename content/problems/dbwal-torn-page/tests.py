import random
import struct
import zlib

import pytest

from _load import load_solution

mod = load_solution(__file__)
seal, is_whole, save, repair = mod.seal, mod.is_whole, mod.save, mod.repair


class Crash(Exception):
    """The power is gone."""


class Disk:
    """The same disk, which also counts its writes."""

    def __init__(self, pages, seed=0):
        self.pages, self.journal = list(pages), bytes(4096)
        self.power, self.writes = None, []
        self.rng = random.Random(seed)

    def write(self, place, page):
        assert len(page) == 4096
        self.writes.append(place)
        for at in self.rng.sample(range(0, 4096, 512), 8):
            if self.power == 0:
                raise Crash
            if self.power is not None:
                self.power -= 1
            there = bytearray(self.journal if place is None else self.pages[place])
            there[at : at + 512] = page[at : at + 512]
            if place is None:
                self.journal = bytes(there)
            else:
                self.pages[place] = bytes(there)


def content(seed):
    return random.Random(seed).randbytes(4088)


def fresh(n=3, seed=0):
    return Disk([seal(i, content(i)) for i in range(n)], seed)


def crash_after(disk, sectors, what):
    """Runs what() until the power fails. Whether it did."""
    disk.power = sectors
    try:
        what()
    except Crash:
        return True
    finally:
        disk.power = None
    return False


def test_a_page_begins_with_its_checksum_and_its_number():
    page = seal(258, content(0))
    assert len(page) == 4096 and page[4:8] == b"\x00\x00\x01\x02"
    assert page[8:] == content(0)
    assert struct.unpack(">I", page[:4])[0] == zlib.crc32(page[4:])
    assert is_whole(page) is True


def test_every_wrong_byte_is_noticed():
    page = seal(7, content(1))
    for at in (0, 3, 4, 7, 8, 2000, 4095):
        broken = bytearray(page)
        broken[at] ^= 16
        assert is_whole(bytes(broken)) is False
    assert not is_whole(bytes(4096))


def test_a_save_writes_the_journal_first():
    disk = fresh()
    save(disk, 2, content(9))
    assert disk.writes == [None, 2]
    assert disk.pages[2] == disk.journal == seal(2, content(9))
    assert disk.pages[0] == seal(0, content(0))


def test_a_crash_at_any_sector_leaves_old_or_new():
    for seed in range(5):
        seen = []
        for sectors in range(17):
            disk = fresh(seed=seed)
            crashed = crash_after(disk, sectors, lambda: save(disk, 1, content(9)))
            assert crashed == (sectors < 16)
            repair(disk)
            assert disk.pages[0] == seal(0, content(0))
            assert disk.pages[2] == seal(2, content(2))
            seen.append(disk.pages[1])
        old, new = seal(1, content(1)), seal(1, content(9))
        # After 8 sectors the journal is complete, and the page is not touched yet.
        assert seen == [old] * 9 + [new] * 8


def test_the_journal_knows_where_its_page_belongs():
    for number in range(3):
        disk = fresh()
        crash_after(disk, 12, lambda: save(disk, number, content(9)))
        assert not is_whole(disk.pages[number])
        repair(disk)
        assert disk.pages[number] == seal(number, content(9))


def test_nothing_is_written_if_nothing_is_torn():
    disk = fresh()
    repair(disk)
    save(disk, 0, content(8))
    disk.writes = []
    repair(disk)
    assert disk.writes == [] and disk.pages[0] == seal(0, content(8))


def test_an_old_journal_does_not_bring_back_an_old_page():
    disk = fresh()
    save(disk, 0, content(8))
    # Somebody has changed the page since then in another way.
    disk.write(0, seal(0, content(9)))
    repair(disk)
    assert disk.pages[0] == seal(0, content(9))


def test_the_power_may_fail_during_the_repair():
    for sectors in range(8):
        disk = fresh()
        crash_after(disk, 11, lambda: save(disk, 1, content(9)))
        assert crash_after(disk, sectors, lambda: repair(disk))
        repair(disk)
        assert disk.pages[1] == seal(1, content(9))


def test_a_long_life_with_many_crashes():
    rng, disk = random.Random(5), fresh(4)
    want = [content(i) for i in range(4)]
    for step in range(200):
        number, text = rng.randrange(4), content(100 + step)
        sectors = rng.randrange(20)
        done = not crash_after(disk, sectors, lambda: save(disk, number, text))
        repair(disk)
        if done or sectors > 8:
            want[number] = text
        assert disk.pages == [seal(i, c) for i, c in enumerate(want)]


def test_a_torn_page_without_a_journal_cannot_be_hidden():
    disk = fresh()
    with pytest.raises(Crash):
        disk.power = 4
        disk.write(1, seal(1, content(9)))
    assert is_whole(disk.pages[1]) is False
