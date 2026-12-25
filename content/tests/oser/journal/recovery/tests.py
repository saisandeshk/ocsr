import pytest
from serving import fail, run

HEADER = 16


@pytest.fixture
def path(tmp_path):
    return tmp_path / "colors.log"


def journal(path, *values):
    """Writes a journal and returns its bytes."""
    r = run("append", path, *values)
    if r.returncode:
        fail(f"append ended with status {r.returncode}: {r.stderr.decode(errors='replace')}")
    good = path.read_bytes()
    if len(good) != sum(HEADER + len(v) for v in values):
        fail(f"The journal has {len(good)} bytes, but each record should have 16 and its value.")
    return good


def last(text):
    lines = text.splitlines(keepends=True)
    return text if len(lines) < 9 else "...\n" + "".join(lines[-3:])


def recovers(path, bytes_, values, end, what):
    """From these bytes, recover prints these values and this last line."""
    path.write_bytes(bytes_)
    r = run("recover", path)
    want, at = "", 0
    for number, value in enumerate(values, 1):
        want += f'{at} {number} "{value}"\n'
        at += HEADER + len(value)
    want += end + "\n"
    got = r.stdout.decode(errors="replace")
    if r.returncode < 0:
        fail(f"{what}: recover was stopped by signal {-r.returncode}.")
    if got != want:
        fail(f"{what}. recover should print\n{last(want)}but it prints\n{last(got)}")
    if r.returncode != end.startswith("damaged"):
        fail(f"{what}: recover ended with status {r.returncode} instead of {end.startswith('damaged'):d}.")
    if path.read_bytes() != bytes_:
        fail(f"{what}: recover has changed the journal.")


def test_a_journal_without_damage_is_complete(path):
    good = journal(path, "red", "blue", "green")
    recovers(path, good, ["red", "blue", "green"], "complete", "Nothing is missing")


def test_an_empty_journal_is_complete(path):
    recovers(path, b"", [], "complete", "The file is empty")


def test_half_of_the_third_record_is_partial(path):
    good = journal(path, "red", "blue", "green")
    recovers(path, good[: 39 + 10], ["red", "blue"], "partial at 39", "Only half of the third record is there")


def test_a_cut_anywhere_in_the_last_record(path):
    good = journal(path, "red", "blue", "green")
    for size in range(40, 60):
        recovers(path, good[:size], ["red", "blue"], "partial at 39", f"The last record has {size - 39} of its 21 bytes")


def test_a_cut_between_two_records_leaves_a_complete_journal(path):
    good = journal(path, "red", "blue", "green")
    recovers(path, good[:39], ["red", "blue"], "complete", "The third record is not there at all")
    recovers(path, good[:19], ["red"], "complete", "Only the first record is there")


def test_a_cut_in_the_only_record(path):
    good = journal(path, "red")
    for size in (1, 15, 16, 18):
        recovers(path, good[:size], [], "partial at 0", f"The only record has {size} of its 19 bytes")


def test_an_empty_last_value_can_be_whole_or_cut(path):
    good = journal(path, "red", "")
    recovers(path, good, ["red", ""], "complete", "The last value is empty")
    recovers(path, good[:-1], ["red"], "partial at 19", "The last header has 15 bytes")


def test_a_damaged_value_in_the_middle(path):
    good = journal(path, "red", "blue", "green")
    recovers(path, good.replace(b"blue", b"glue"), ["red"], "damaged at 19", "The second value was changed")
    recovers(path, good.replace(b"red", b"bed"), [], "damaged at 0", "The first value was changed")


def test_any_damaged_byte_in_a_header_in_the_middle(path):
    good = journal(path, "red", "blue", "green", "white")
    for at in range(19, 19 + HEADER):
        for flip in (0x01, 0x80):
            bad = good[:at] + bytes([good[at] ^ flip]) + good[at + 1 :]
            recovers(path, bad, ["red"], "damaged at 19", f"Byte {at - 19} in the header of the second of four records was changed")


def test_damage_in_front_of_a_partial_record_is_still_damage(path):
    good = journal(path, "red", "blue", "green", "white")
    recovers(path, good.replace(b"blue", b"glue")[:-3], ["red"], "damaged at 19", "The second value was changed, and the fourth record was cut")


def test_a_journal_of_many_records(path):
    values = [f"value {i}" for i in range(2000)]
    good = journal(path, *values)
    recovers(path, good[:-1], values[:-1], f"partial at {len(good) - HEADER - len(values[-1])}", "Of 2000 records the last one was cut")
