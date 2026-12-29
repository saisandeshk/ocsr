import random

from _load import load_solution

mod = load_solution(__file__)
Locks, Files = mod.Locks, mod.Files


def test_only_one_gets_the_lock():
    locks = Locks(10)
    assert locks.take("a", "x", 0) == 1
    assert locks.take("a", "y", 9.9) is None and locks.take("a", "x", 9.9) is None
    assert locks.take("b", "y", 9.9) == 2
    assert locks.take("a", "y", 10) == 3


def test_the_time_can_be_extended_again_and_again():
    locks = Locks(10)
    token = locks.take("a", "x", 0)
    for now in (9, 18, 27):
        assert locks.renew("a", token, now) is True
    assert locks.take("a", "y", 36) is None
    assert locks.renew("a", token, 37) is False
    # It has run out, and stays so, though nobody else has it.
    assert locks.renew("a", token, 38) is False
    assert locks.take("a", "x", 38) == 2


def test_only_the_owner_can_extend_or_give_back():
    locks = Locks(10)
    old = locks.take("a", "x", 0)
    new = locks.take("a", "y", 12)
    assert locks.renew("a", old, 13) is False
    locks.give_back("a", old, 13)
    assert locks.take("a", "z", 14) is None
    locks.give_back("a", new, 15)
    assert locks.take("a", "z", 15) == 3
    locks.give_back("unknown", 1, 16)
    assert locks.renew("unknown", 1, 16) is False


def test_numbers_grow_after_a_lock_was_given_back():
    locks, tokens = Locks(5), []
    for now in range(6):
        tokens.append(locks.take("a", "x", now))
        locks.give_back("a", tokens[-1], now)
    assert tokens == [1, 2, 3, 4, 5, 6]


def test_the_store_refuses_old_numbers():
    files = Files()
    assert files.read("f") is None
    assert files.write("f", 3, "three") is True
    assert files.write("f", 2, "two") is False and files.read("f") == "three"
    assert files.write("f", 3, "again") is True and files.read("f") == "again"
    assert files.write("f", 7, "") is True and files.write("f", 3, "x") is False
    assert files.read("f") == ""


def test_each_file_counts_for_itself():
    files = Files()
    files.write("f", 9, "nine")
    assert files.write("g", 1, "one") is True and files.read("g") == "one"


def test_programs_that_fall_asleep_do_no_harm():
    rng = random.Random(4)
    refused = 0
    for _ in range(100):
        locks, files, sleepers, accepted = Locks(5), Files(), [], []
        for now in range(60):
            token = locks.take("f", f"p{now}", now)
            if token:
                # Between getting the lock and writing, some sleep for very long.
                sleepers.append((now + rng.choice([1, 2, 4, 9, 17]), token))
            for wake, token in [s for s in sleepers if s[0] == now]:
                if files.write("f", token, f"text {token}"):
                    accepted.append(token)
                else:
                    refused += 1
                    assert token < max(accepted)
                locks.give_back("f", token, now)
        assert accepted == sorted(accepted)
        assert files.read("f") == f"text {accepted[-1]}"
    assert refused > 50
