import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
Transaction, Conflict, Store = mod.Transaction, mod.Conflict, mod.Store


def bank(**accounts):
    """A store in which one transaction has made these accounts."""
    store = Store()
    first = Transaction(store)
    for name, amount in accounts.items():
        first.set(name, amount)
    first.commit()
    return store


def look(store, *keys):
    """What a new transaction sees."""
    now = Transaction(store)
    return tuple(now.get(key) for key in keys)


def transfer(store, source, target, amount):
    tx = Transaction(store)
    tx.set(source, tx.get(source) - amount)
    tx.set(target, tx.get(target) + amount)
    return tx


def test_what_was_committed_is_seen_by_later_ones():
    store = bank(ann=100, bob=50)
    assert look(store, "ann", "bob", "eve") == (100, 50, None)
    assert store.lock == {}


def test_a_transaction_sees_its_own_writes_and_nobody_else_does():
    store = bank(ann=100)
    tx = Transaction(store)
    tx.set("ann", 1)
    assert tx.get("ann") == 1 and look(store, "ann") == (100,)
    tx.commit()
    assert look(store, "ann") == (1,)


def test_the_picture_stands_still_while_others_commit():
    store = bank(ann=100, bob=0)
    old = Transaction(store)
    assert old.get("ann") == 100
    transfer(store, "ann", "bob", 30).commit()
    assert (old.get("ann"), old.get("bob")) == (100, 0)
    assert look(store, "ann", "bob") == (70, 30)


def test_the_tables_after_each_step():
    store = Store()
    tx = Transaction(store)
    tx.set("a", 1)
    tx.set("b", 2)
    tx.prewrite()
    assert store.data == {("a", 1): 1, ("b", 1): 2} and store.write == {}
    assert store.lock == {"a": (1, "a"), "b": (1, "a")}
    assert tx.commit_primary() == 2
    assert store.write == {"a": {2: 1}} and store.lock == {"b": (1, "a")}
    tx.commit_rest()
    assert store.write == {"a": {2: 1}, "b": {2: 1}} and store.lock == {}


def test_of_two_that_change_the_same_key_the_second_fails():
    store = bank(ann=100, bob=0, eve=0)
    one, two = transfer(store, "ann", "bob", 30), transfer(store, "eve", "ann", 5)
    one.commit()
    with pytest.raises(Conflict):
        two.commit()
    assert look(store, "ann", "bob", "eve") == (70, 30, 0)
    assert store.lock == {} and len(store.data) == 5


def test_a_crash_before_the_primary_leaves_nothing():
    store = bank(ann=100, bob=0)
    transfer(store, "ann", "bob", 30).prewrite()
    assert set(store.lock) == {"ann", "bob"}
    assert look(store, "bob", "ann") == (0, 100)
    assert store.lock == {} and len(store.data) == 2


def test_a_crash_after_the_primary_leaves_everything():
    store = bank(ann=100, bob=0)
    tx = transfer(store, "ann", "bob", 30)
    tx.prewrite()
    time = tx.commit_primary()
    assert set(store.lock) == {"bob"}
    assert look(store, "bob", "ann") == (30, 70)
    assert store.lock == {} and store.write["bob"][time] == tx.start


def test_a_writer_too_clears_away_what_a_crash_has_left():
    store = bank(ann=100, bob=0)
    transfer(store, "ann", "bob", 30).prewrite()
    late = transfer(store, "bob", "ann", 0)
    late.commit()
    assert look(store, "ann", "bob") == (100, 0)
    half = transfer(store, "ann", "bob", 30)
    half.prewrite()
    blind = Transaction(store)
    blind.set("bob", 7)
    half.commit_primary()
    # The commit is later than the start of the other one.
    with pytest.raises(Conflict):
        blind.commit()
    assert look(store, "ann", "bob") == (70, 30)


def test_one_that_was_given_up_by_others_cannot_commit_any_more():
    store = bank(ann=100, bob=0)
    slow = transfer(store, "ann", "bob", 30)
    slow.prewrite()
    assert look(store, "bob") == (0,)
    with pytest.raises(Conflict):
        slow.commit_primary()
    assert look(store, "ann", "bob") == (100, 0) and store.lock == {}


def test_a_lock_of_a_later_transaction_is_left_alone():
    store = bank(ann=100, bob=0)
    old = Transaction(store)
    new = transfer(store, "ann", "bob", 30)
    new.prewrite()
    assert old.get("ann") == 100 and set(store.lock) == {"ann", "bob"}
    new.commit_primary()
    assert (old.get("ann"), old.get("bob")) == (100, 0) and set(store.lock) == {"bob"}


def test_two_that_change_different_keys_both_commit():
    # Each sees that the other doctor is on duty, and goes home.
    store = bank(ann="on duty", bob="on duty")
    one, two = Transaction(store), Transaction(store)
    for tx, me, other in ((one, "ann", "bob"), (two, "bob", "ann")):
        assert tx.get(other) == "on duty"
        tx.set(me, "at home")
    one.commit()
    two.commit()
    assert look(store, "ann", "bob") == ("at home", "at home")


def test_a_transaction_that_only_reads_needs_no_commit():
    store = bank(ann=100)
    tx = Transaction(store)
    tx.get("ann")
    tx.commit()
    assert store.write == {"ann": {2: 1}} and store.lock == {}


def test_no_money_is_made_or_lost_by_crashes_in_any_step():
    names, rng = [f"account {i}" for i in range(5)], random.Random(0)
    store, open_ones, done = bank(**dict.fromkeys(names, 100)), [], 0
    for _ in range(3000):
        if len(open_ones) < 4:
            tx = transfer(store, *rng.sample(names, 2), rng.randint(1, 9))
            open_ones.append((tx, [tx.commit_rest, tx.commit_primary, tx.prewrite]))
        tx, steps = item = rng.choice(open_ones)
        try:
            done += steps.pop()() is not None
        except Conflict:
            steps.clear()
        if not steps or rng.random() < 0.1:
            open_ones.remove(item)
        if rng.random() < 0.2:
            assert sum(look(store, *names)) == 500
    assert done > 100 and sum(look(store, *names)) == 500
