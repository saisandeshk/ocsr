import copy
import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
write, read, breaks = mod.write, mod.read, mod.breaks

A = {1: ("name", "text", ""), 4: ("age", "int", 0), 6: ("role", "text", "guest")}


def test_only_numbers_travel_and_defaults_stay_at_home():
    assert write(A, {"name": "Eva", "age": 0, "role": "admin"}) == {
        1: "Eva",
        6: "admin",
    }
    assert write(A, {"role": "guest"}) == {} and write(A, {}) == {}


def test_a_record_has_all_names():
    assert read(A, {4: 30}) == {"name": "", "age": 30, "role": "guest"}
    assert read({}, {}) == {}


def test_unknown_fields_are_kept_apart_and_come_back():
    message = {1: "Eva", 9: [1, 2], 12: "x"}
    record = read(A, message)
    assert record == {
        "name": "Eva",
        "age": 0,
        "role": "guest",
        "?": {9: [1, 2], 12: "x"},
    }
    record["age"] = 31
    before = copy.deepcopy(record)
    assert write(A, record) == {1: "Eva", 9: [1, 2], 12: "x", 4: 31}
    assert record == before and message == {1: "Eva", 9: [1, 2], 12: "x"}
    record["?"].clear()
    assert len(message) == 3


def test_a_name_that_nobody_knows():
    with pytest.raises(KeyError):
        write(A, {"nmae": "Eva"})


def test_the_reader_puts_in_its_own_default():
    other = {6: ("role", "text", "member")}
    assert read(other, write(A, {"role": "guest"})) == {"role": "member"}


def test_harmless_changes_are_no_breaks():
    new = {
        1: ("full_name", "text", "?"),
        4: ("age", "int", -1),
        6: ("role", "text", "guest"),
    }
    new[7] = ("city", "text", "")
    assert breaks(A, new) == [] and breaks(A, A) == [] and breaks({}, A) == []


def test_each_rule_on_its_own():
    kinds = A | {4: ("age", "text", "")}
    assert breaks(A, kinds) == [4]
    assert breaks(A, A | {2: ("city", "text", "")}, reserved=[2, 3]) == [2]
    moved = {1: A[1], 5: A[4], 6: A[6]}
    assert breaks(A, moved) == [4, 5] and breaks(A, moved, reserved={4}) == [5]
    assert (
        breaks(A, {1: A[1]}) == [4, 6] and breaks(A, {1: A[1]}, reserved=[4, 6]) == []
    )


def test_two_names_that_change_places():
    # The kinds are the same, so nothing can be seen, except by the names.
    swapped = {1: ("role", "text", ""), 4: A[4], 6: ("name", "text", "guest")}
    assert breaks(A, swapped) == []
    new = {1: A[1], 4: A[4], 6: A[6], 8: ("name", "int", 0)}
    assert breaks(A, new, reserved=[8]) == [8]


def test_without_breaks_every_value_arrives():
    rng = random.Random(2)
    for _ in range(300):
        old = {
            n: (f"f{n}", rng.choice(["int", "text"]), None)
            for n in rng.sample(range(1, 9), 4)
        }
        new = {n: f for n, f in old.items() if rng.random() < 0.9}
        for n in rng.sample(range(1, 12), 2):
            new[n] = (f"f{rng.randint(1, 12)}", rng.choice(["int", "text"]), None)
        reserved = rng.sample(range(1, 12), 3)
        if len({f[0] for f in new.values()}) < len(new) or breaks(old, new, reserved):
            continue
        value = {"int": 5, "text": "five"}
        record = {name: value[kind] for name, kind, _ in old.values()}
        seen = read(new, write(old, record))
        for n, (name, kind, _) in new.items():
            assert seen[name] == (value[kind] if n in old else None)
        assert read(old, write(new, seen)) == record
