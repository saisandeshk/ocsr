import json
import random
import struct
import zlib

from _load import load_solution

mod = load_solution(__file__)
record, read_log, Store = mod.record, mod.read_log, mod.Store


def test_a_record_is_a_head_and_a_body():
    assert record(b"hello") == b"\x00\x00\x00\x05\x46\xf6\xd4\x86hello"
    assert record(b"") == b"\x00\x00\x00\x00\x21\x44\xdf\x1c"
    assert len(record(b"x" * 300)) == 308 and record(b"x" * 300)[2:4] == b"\x01\x2c"


def test_records_are_read_one_after_the_other():
    bodies = [b"one", b"", b"three\n\x00\xff", b"x" * 1000, b""]
    file = b"".join(map(record, bodies))
    assert read_log(file) == (bodies, len(file))
    assert read_log(b"") == ([], 0) and read_log(bytearray(file))[0] == bodies


def test_reading_stops_at_an_incomplete_record():
    one, two = record(b"first"), record(b"second one")
    for cut in range(len(two)):
        assert read_log(one + two[:cut]) == ([b"first"], len(one))


def test_reading_stops_at_a_wrong_checksum():
    file = bytearray(record(b"first") + record(b"second") + record(b"third"))
    for at in range(len(record(b"first")), len(record(b"first") + record(b"second"))):
        broken = bytearray(file)
        broken[at] ^= 1
        bodies, good = read_log(broken)
        assert bodies[0] == b"first" and b"third" not in bodies
        assert good == len(record(b"first"))


def test_the_last_word_on_a_key_counts():
    store = Store(bytearray())
    assert store.get("a") is None
    store.set("a", 1)
    store.set("b", "two\twords\n")
    store.set("a", 3)
    assert store.get("a") == 3 and store.get("b") == "two\twords\n"
    store.delete("a")
    assert store.get("a") is None


def test_the_file_holds_what_the_page_says():
    file = bytearray()
    store = Store(file)
    store.set("a", 1)
    store.set("a", 1)
    store.delete("nobody")
    store.delete("a")
    want = [["a", 1], ["a", 1], ["a", None]]
    assert file == b"".join(record(json.dumps(x).encode()) for x in want)


def test_a_store_that_is_opened_again_is_the_same():
    rng, file, want = random.Random(0), bytearray(), {}
    for _ in range(20):
        store = Store(file)
        for _ in range(10):
            key = rng.choice("abcdef")
            if rng.random() < 0.3:
                store.delete(key)
                want.pop(key, None)
            else:
                want[key] = rng.randrange(100)
                store.set(key, want[key])
        assert {k: Store(file).get(k) for k in "abcdef"} == {
            k: want.get(k) for k in "abcdef"
        }


def test_after_a_crash_at_any_byte_a_beginning_is_left():
    file, states, ends = bytearray(), [{}], [0]
    store = Store(file)
    for step, key in enumerate("abacabad"):
        store.delete(key) if step == 4 else store.set(key, step)
        states.append({k: store.get(k) for k in "abcd" if store.get(k) is not None})
        ends.append(len(file))
    for cut in range(len(file) + 1):
        whole = max(i for i, end in enumerate(ends) if end <= cut)
        found = Store(bytearray(file[:cut]))
        assert {k: found.get(k) for k in "abcd" if found.get(k) is not None} == states[
            whole
        ]


def test_what_is_written_after_a_crash_is_not_lost():
    file = bytearray()
    Store(file).set("a", 1)
    good = len(file)
    Store(file).set("a", 2)
    del file[-3:]
    store = Store(file)
    assert len(file) == good and store.get("a") == 1
    store.set("b", 5)
    assert Store(file).get("a") == 1 and Store(file).get("b") == 5


def test_bytes_that_arrived_in_the_wrong_order_are_noticed():
    # The end of the record is on the disk, and its middle is still zeros.
    file = bytearray()
    Store(file).set("a", "x" * 40)
    good = len(file)
    Store(file).set("a", "y" * 40)
    file[good + 12 : good + 30] = bytes(18)
    assert Store(file).get("a") == "x" * 40 and len(file) == good


def test_zeros_at_the_end_are_not_a_row_of_empty_records():
    file = bytearray()
    Store(file).set("a", 1)
    good = len(file)
    file += bytes(100)
    assert read_log(file)[1] == good
    assert Store(file).get("a") == 1 and len(file) == good


def test_reading_a_value_does_not_need_the_file():
    file = bytearray()
    store = Store(file)
    store.set("a", 1)
    del file[:]
    assert store.get("a") == 1


def test_the_head_is_read_as_a_number_without_a_sign():
    body = b"hey"
    checksum = zlib.crc32(b"\x00\x00\x00\x03hey")
    assert checksum > 2**31 and record(body)[4:8] == struct.pack(">I", checksum)
    assert read_log(record(body)) == ([body], 11)
