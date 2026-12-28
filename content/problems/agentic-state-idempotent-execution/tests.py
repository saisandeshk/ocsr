import json
import sqlite3

import pytest

from _load import load_solution

once = load_solution(__file__).once


def new_db():
    db = sqlite3.connect(":memory:")
    db.execute(
        "CREATE TABLE answers "
        "(key TEXT PRIMARY KEY, request TEXT NOT NULL, answer TEXT NOT NULL)"
    )
    db.execute(
        "CREATE TABLE payments "
        "(id INTEGER PRIMARY KEY, name TEXT NOT NULL, cents INTEGER NOT NULL)"
    )
    return db


def paying(cents, answer="paid", error=None):
    """Work that enters a payment, and then answers or fails."""

    def work(db):
        db.execute("INSERT INTO payments (name, cents) VALUES ('Ana', ?)", (cents,))
        if error:
            raise error
        return answer

    return work


def cents(db):
    return [row[0] for row in db.execute("SELECT cents FROM payments ORDER BY id")]


def test_a_new_key_does_the_work():
    db = new_db()
    assert once(db, "a", {"cents": 5}, paying(5, {"id": 1, "to": ["Ana"]})) == {
        "id": 1,
        "to": ["Ana"],
    }
    assert cents(db) == [5]


def test_the_key_the_request_and_the_answer_are_stored():
    db = new_db()
    once(db, "a", {"cents": 5}, paying(5, {"id": 1}))
    ((key, request, answer),) = db.execute(
        "SELECT key, request, answer FROM answers"
    ).fetchall()
    assert (key, json.loads(request), json.loads(answer)) == (
        "a",
        {"cents": 5},
        {"id": 1},
    )


def test_the_same_key_gets_the_first_answer():
    db = new_db()
    once(db, "a", {"cents": 5}, paying(5, "first"))
    for _ in range(3):
        assert once(db, "a", {"cents": 5}, paying(5, "second")) == "first"
    assert cents(db) == [5], "the work was done again"


def test_two_keys_are_two_payments():
    db = new_db()
    assert [once(db, key, {"cents": 5}, paying(5, key)) for key in "abab"] == [
        "a",
        "b",
        "a",
        "b",
    ]
    assert cents(db) == [5, 5]


def test_another_request_with_the_same_key_is_an_error():
    db = new_db()
    once(db, "a", {"to": "Ana", "cents": 5}, paying(5))
    with pytest.raises(ValueError):
        once(db, "a", {"to": "Ana", "cents": 50}, paying(50))
    assert once(db, "a", {"cents": 5, "to": "Ana"}, paying(5)) == "paid", (
        "the order of the entries does not matter"
    )
    assert cents(db) == [5]


def test_failed_work_leaves_nothing_behind():
    db = new_db()
    with pytest.raises(TimeoutError):
        once(db, "a", {"cents": 5}, paying(5, error=TimeoutError()))
    assert cents(db) == [], "half of the work has stayed"
    assert once(db, "a", {"cents": 5}, paying(5)) == "paid" and cents(db) == [5]


def test_work_whose_answer_cannot_be_stored_does_not_count():
    db = new_db()
    with pytest.raises(TypeError):
        once(db, "a", {"cents": 5}, paying(5, answer=object()))
    assert cents(db) == [], "the payment was made, but nobody knows its key"


def test_the_answer_none_is_an_answer():
    db = new_db()
    assert (
        once(db, "a", {}, paying(5, None)) is None
        and once(db, "a", {}, paying(5, None)) is None
    )
    assert cents(db) == [5]


def test_everything_is_committed_at_the_end():
    db = new_db()
    once(db, "a", {"cents": 5}, paying(5))
    assert not db.in_transaction
    db.rollback()
    assert (
        cents(db) == [5] and once(db, "a", {"cents": 5}, paying(5, "again")) == "paid"
    )
