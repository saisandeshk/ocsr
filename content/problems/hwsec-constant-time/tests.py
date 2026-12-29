import random

from _load import load_solution

mod = load_solution(__file__)
is_zero, choose, same, look_up = mod.is_zero, mod.choose, mod.same, mod.look_up
Secret = mod.Secret
TOP = 2**32 - 1


def watch(function, *args):
    """The result, and the operations on the way to it."""
    Secret.trace.clear()
    result = function(*args)
    trace = tuple(Secret.trace)
    assert isinstance(result, Secret) and "reveal" not in trace
    return result.reveal(), trace


def secrets(values):
    return [Secret(v) for v in values]


def test_zero_is_told_from_all_other_numbers():
    assert watch(is_zero, Secret(0))[0] == 1
    assert [watch(is_zero, Secret(x))[0] for x in (1, 2, 255, 256)] == [0, 0, 0, 0]


def test_numbers_with_the_highest_bit_are_not_zero():
    for x in (2**31 - 1, 2**31, 2**31 + 1, TOP - 1, TOP):
        assert watch(is_zero, Secret(x))[0] == 0, x


def test_the_bit_chooses_one_of_two():
    assert watch(choose, Secret(1), Secret(7), Secret(9))[0] == 7
    assert watch(choose, Secret(0), Secret(7), Secret(9))[0] == 9


def test_whole_words_can_be_chosen_and_plain_numbers():
    for a, b in ((TOP, 0), (0, TOP), (2**31, 5), (6, 6)):
        assert watch(choose, Secret(1), a, b)[0] == a
        assert watch(choose, Secret(0), a, b)[0] == b
        assert watch(choose, Secret(1), a, Secret(b))[0] == a
        assert watch(choose, Secret(0), Secret(a), b)[0] == b


def test_equal_lists_are_the_same():
    assert watch(same, secrets(b"abc"), secrets(b"abc"))[0] == 1
    assert watch(same, [], [])[0] == 1
    assert watch(same, secrets([0, 255]), secrets([0, 255]))[0] == 1


def test_one_different_byte_is_enough_wherever_it_is():
    for i in range(5):
        for value in (0, 129, 255):
            other = [1, 2, 3, 4, 5]
            other[i] = value
            assert watch(same, secrets([1, 2, 3, 4, 5]), secrets(other))[0] == 0


def test_differences_do_not_cancel_each_other():
    # The same bit differs twice, and the sums are equal.
    assert watch(same, secrets([1, 1]), secrets([0, 0]))[0] == 0
    assert watch(same, secrets([1, 2]), secrets([2, 1]))[0] == 0
    assert watch(same, secrets([128] * 4), secrets([0] * 4))[0] == 0


def test_every_entry_of_a_table_can_be_found():
    table = [5, 0, TOP, 2**31, 5, 77, 1]
    assert [watch(look_up, table, Secret(i))[0] for i in range(7)] == table
    assert [watch(look_up, secrets(table), Secret(i))[0] for i in range(7)] == table
    assert watch(look_up, [42], Secret(0))[0] == 42


def test_the_steps_are_the_same_for_all_secrets():
    rng = random.Random(0)
    numbers = [0, 1, 2**31, TOP] + [rng.randrange(2**32) for _ in range(20)]
    assert len({watch(is_zero, Secret(x))[1] for x in numbers}) == 1
    assert len({watch(choose, Secret(b), Secret(3), Secret(4))[1] for b in (0, 1)}) == 1
    key = secrets(b"swordfish")
    guesses = (b"swordfish", b"swordfisx", b"xwordfish", b"\0" * 9)
    assert len({watch(same, key, secrets(g))[1] for g in guesses}) == 1
    table = [rng.randrange(256) for _ in range(16)]
    assert len({watch(look_up, table, Secret(i))[1] for i in range(16)}) == 1
