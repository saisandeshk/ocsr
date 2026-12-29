import json
import random

from _load import load_solution

mod = load_solution(__file__)
Store = mod.Store


def pack(key, value):
    body = json.dumps([key, value]).encode()
    return b"%06d" % len(body) + body


class Disk:
    """A file that notices whatever is done to it."""

    def __init__(self, file=b""):
        self.file = bytearray(file)
        self.reads = self.bytes_read = 0

    def append(self, data):
        self.file += data
        return len(self.file) - len(data)

    def read(self, at, length):
        assert 0 <= at and at + length <= len(self.file)
        self.reads += 1
        self.bytes_read += length
        return bytes(self.file[at : at + length])

    def size(self):
        return len(self.file)


def test_what_is_set_can_be_read():
    store = Store(Disk())
    store.set("a", 1)
    store.set("b", [1, "zwei", None])
    assert store.get("a") == 1 and store.get("b") == [1, "zwei", None]
    assert store.get("c") is None


def test_the_newest_record_counts():
    disk = Disk()
    store = Store(disk)
    for value in (1, "a longer one", 3):
        store.set("a", value)
        assert store.get("a") == value
    assert disk.file == pack("a", 1) + pack("a", "a longer one") + pack("a", 3)


def test_one_read_of_one_record_is_enough():
    disk = Disk()
    store = Store(disk)
    for i in range(200):
        store.set(f"key {i}", "x" * i)
    disk.reads = disk.bytes_read = 0
    assert store.get("key 150") == "x" * 150
    assert disk.reads == 1 and disk.bytes_read == len(pack("key 150", "x" * 150))


def test_a_key_without_a_value_needs_no_read():
    disk = Disk()
    store = Store(disk)
    store.set("a", 1)
    store.delete("a")
    disk.reads = 0
    assert store.get("a") is None and store.get("never") is None and disk.reads == 0


def test_a_deletion_is_a_record_and_only_if_needed():
    disk = Disk()
    store = Store(disk)
    store.delete("a")
    assert disk.file == b""
    store.set("a", 1)
    store.delete("a")
    store.delete("a")
    assert disk.file == pack("a", 1) + pack("a", None)
    store.set("a", 2)
    assert store.get("a") == 2


def test_the_index_is_built_from_the_file():
    file = pack("a", 1) + pack("b", 2) + pack("a", 3) + pack("b", None) + pack("ü", 4)
    disk = Disk(file)
    store = Store(disk)
    assert disk.reads == 1 and disk.bytes_read == len(file)
    assert [store.get(k) for k in "abü"] == [3, None, 4] and disk.file == file


def test_zero_and_nothing_are_not_the_same():
    store = Store(Disk())
    for value in (0, "", False, []):
        store.set("a", value)
        assert (
            store.get("a") == value and Store(Disk(store.disk.file)).get("a") == value
        )


def test_a_clean_copy_has_one_record_for_each_key():
    old = Disk(
        pack("a", 1) + pack("b", 2) + pack("c", 3) + pack("a", 4) + pack("c", None)
    )
    file, new = bytes(old.file), Disk()
    small = Store(old).compact(new)
    assert new.file == pack("b", 2) + pack("a", 4) and small.disk is new
    assert [small.get(k) for k in "abc"] == [4, 2, None] and old.file == file


def test_the_copy_lives_on_and_the_old_one_too():
    store = Store(Disk())
    for i in range(10):
        store.set("a", i)
    small = store.compact(Disk())
    small.set("a", "new")
    assert small.get("a") == "new" and store.get("a") == 9
    assert small.compact(Disk()).disk.file == pack("a", "new")
    assert Store(Disk()).compact(Disk()).disk.size() == 0


def test_a_long_life_agrees_with_a_dictionary():
    rng, store, want = random.Random(0), Store(Disk()), {}
    for step in range(3000):
        key = f"k{rng.randrange(30)}"
        if rng.random() < 0.3:
            store.delete(key)
            want.pop(key, None)
        else:
            want[key] = rng.randrange(1000)
            store.set(key, want[key])
        if step % 500 == 250:
            store = store.compact(Disk())
            assert store.disk.size() == sum(len(pack(k, v)) for k, v in want.items())
        if step % 500 == 499:
            store = Store(store.disk)
        key = f"k{rng.randrange(30)}"
        assert store.get(key) == want.get(key)
