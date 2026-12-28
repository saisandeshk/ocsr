import math
from fractions import Fraction

from _load import load_solution

mod = load_solution(__file__)
same_key, count_values = mod.same_key, mod.count_values

NAN = float("nan")


class Always:
    """Equal to everything, with a hash that one can choose."""

    def __init__(self, number):
        self.number = number

    def __eq__(self, other):
        return True

    def __hash__(self):
        return self.number


def kinds(pairs):
    return [(type(value), count) for value, count in pairs]


def test_equal_texts_are_one_key():
    assert (
        same_key("ab", "a" + "b") is True
        and same_key("ab", "ba") is False
        and same_key((1, 2), (1.0, 2)) is True
    )


def test_numbers_of_all_types_are_one_key():
    assert (
        same_key(1, 1.0)
        and same_key(True, 1.0)
        and same_key(0, False)
        and same_key(Fraction(1, 2), 0.5)
    )
    assert not same_key(1, "1") and not same_key(None, 0)


def test_nan_is_found_only_as_the_same_object():
    assert same_key(NAN, NAN) is True and same_key(NAN, float("nan")) is False


def test_an_equal_hash_is_not_enough():
    assert not same_key(-1, -2) and not same_key(2**61 - 1, 0)


def test_equality_without_an_equal_hash_is_not_enough():
    assert same_key(Always(7), Always(7)) and not same_key(Always(7), Always(8))


def test_the_rule_agrees_with_a_real_dictionary():
    things = [
        0,
        -0.0,
        False,
        1,
        True,
        1.0,
        "1",
        "",
        None,
        (),
        NAN,
        float("nan"),
        -1,
        -2,
        2**61 - 1,
        Always(3),
        Always(4),
    ]
    for a in things:
        for b in things:
            assert same_key(a, b) == (len({a: 0, b: 0}) == 1)


def test_counting_plain_values_in_their_order():
    assert (
        count_values(["b", "a", "b", None, "b"]) == [("b", 3), ("a", 1), (None, 1)]
        and count_values([]) == []
    )


def test_types_are_kept_apart():
    got = count_values([True, 1, 1.0, 1, "1", True, 0, False])
    assert kinds(got) == [
        (bool, 2),
        (int, 2),
        (float, 1),
        (str, 1),
        (int, 1),
        (bool, 1),
    ]


def test_every_nan_is_the_same_value():
    values = [float("nan"), 2.0, NAN, float("inf") - float("inf"), 2.0, None]
    got = count_values(values)
    assert (
        [count for _, count in got] == [3, 2, 1]
        and math.isnan(got[0][0])
        and got[2] == (None, 1)
    )
