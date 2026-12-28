import hashlib
import random

from _load import load_solution

mod = load_solution(__file__)
row_hash, fingerprint, without = mod.row_hash, mod.fingerprint, mod.without


def test_a_row_is_hashed_as_json():
    want = int(hashlib.sha256(b'{"a": 1, "b": "x"}').hexdigest(), 16)
    assert row_hash({"a": 1, "b": "x"}) == want and row_hash({"b": "x", "a": 1}) == want


def test_no_rows_change_nothing():
    assert fingerprint([]) == 0 and fingerprint([], start=17) == 17


def test_the_order_of_the_rows_does_not_matter():
    rows = [{"id": i, "v": i * i} for i in range(50)]
    mixed = rows[:]
    random.Random(0).shuffle(mixed)
    assert fingerprint(rows) == fingerprint(mixed)


def test_a_doubled_row_is_noticed():
    a, b = {"id": 1}, {"id": 2}
    assert (
        len(
            {fingerprint(r) for r in ([], [a], [a, a], [a, a, b, b], [a, b], [a, a, a])}
        )
        == 6
    )


def test_types_are_kept_apart():
    values = [1, "1", None, "None", True, "true", 0, ""]
    assert len({fingerprint([{"x": v}]) for v in values}) == len(values)


def test_a_value_belongs_to_its_column():
    assert fingerprint([{"a": 1, "b": 2}]) != fingerprint([{"a": 2, "b": 1}])
    assert fingerprint([{"a": 1}, {"b": 2}]) != fingerprint([{"a": 1, "b": 2}])


def test_the_number_stays_in_its_range():
    rows = [{"id": i} for i in range(40)]
    total = sum(row_hash(r) for r in rows)
    assert total >= 2**256 and fingerprint(rows) == total % 2**256


def test_it_can_be_continued_and_taken_back():
    rows = [{"id": i} for i in range(30)]
    half = fingerprint(rows[:15])
    assert fingerprint(iter(rows[15:]), start=half) == fingerprint(rows)
    assert without(fingerprint(rows), rows[15:]) == half
    assert without(fingerprint(rows[:1]), iter(rows[:1])) == 0
    assert 0 <= without(5, [{"id": 1}]) < 2**256
