import time

import pytest

from _load import load_solution

Store = load_solution(__file__).Store


class Oops(Exception):
    pass


def filled(**values):
    store = Store()
    for key, value in values.items():
        store.write(key, value)
    return store


def missing(store, key):
    try:
        store.read(key)
    except KeyError:
        return True
    return False


def test_without_a_transaction_every_change_holds():
    store = filled(a=1, b=2)
    store.write("a", 5)
    store.delete("b")
    assert store.read("a") == 5 and missing(store, "b")
    with pytest.raises(KeyError):
        store.delete("b")


def test_a_block_that_ends_well_keeps_its_changes():
    store = filled(a=1, b=2)
    with store.transaction():
        store.write("a", store.read("a") + 1)
        store.write("a", store.read("a") + 1)
        store.delete("b")
        assert store.read("a") == 3 and missing(store, "b"), (
            "a transaction sees its own changes"
        )
    assert store.read("a") == 3 and missing(store, "b")


def test_an_error_takes_everything_back_and_goes_on():
    store = filled(a=1, b=2)
    with pytest.raises(Oops):
        with store.transaction():
            store.write("a", 10)
            store.write("b", 20)
            raise Oops
    assert (store.read("a"), store.read("b")) == (1, 2)


def test_a_new_key_is_gone_again_and_a_deleted_one_is_back():
    store = filled(old=None)
    with pytest.raises(Oops):
        with store.transaction():
            store.delete("old")
            store.write("new", 1)
            store.delete("new")
            store.write("new", 2)
            raise Oops
    assert (
        missing(store, "new")
        and not missing(store, "old")
        and store.read("old") is None
    )


def test_many_changes_of_one_key_lead_back_to_the_first_value():
    store = filled(a="first")
    with pytest.raises(Oops):
        with store.transaction():
            for value in ["second", "third", "fourth"]:
                store.write("a", value)
            raise Oops
    assert store.read("a") == "first"


def test_an_inner_block_fails_alone():
    store = filled(a=1)
    with store.transaction():
        store.write("a", 2)
        with pytest.raises(Oops):
            with store.transaction():
                store.write("a", 3)
                store.write("b", 3)
                raise Oops
        assert store.read("a") == 2 and missing(store, "b")
        store.write("c", 4)
    assert (store.read("a"), store.read("c")) == (2, 4)


def test_an_outer_failure_takes_the_inner_block_along():
    store = filled(a=1)
    with pytest.raises(Oops):
        with store.transaction():
            store.write("a", 2)
            with store.transaction():
                store.write("a", 3)
                store.write("b", 3)
            assert store.read("a") == 3
            raise Oops
    assert store.read("a") == 1 and missing(store, "b")


def test_what_was_finished_before_is_left_alone():
    store = filled(a=1)
    with store.transaction():
        store.write("a", 2)
    store.write("b", 1)
    with pytest.raises(Oops):
        with store.transaction():
            store.write("b", 9)
            raise Oops
    assert (store.read("a"), store.read("b")) == (2, 1)


def test_a_small_change_in_a_large_store_is_quick():
    store = filled(**{f"key {n}": n for n in range(200_000)})
    began = time.thread_time()
    for n in range(1000):
        with store.transaction():
            store.write("key 7", n)
    assert time.thread_time() - began < 0.5, (
        "is the whole store copied for each transaction?"
    )
