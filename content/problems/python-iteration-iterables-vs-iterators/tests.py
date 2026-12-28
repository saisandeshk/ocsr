import io

from _load import load_solution

_module = load_solution(__file__)
is_used_up_by_a_loop = _module.is_used_up_by_a_loop
shares = _module.shares


def test_what_can_be_walked_through_again():
    for items in ([1, 2], (1, 2), "ab", {1: 2}, {1, 2}, range(5), []):
        assert is_used_up_by_a_loop(items) is False, items


def test_what_can_be_walked_through_once():
    for items in (
        iter([1]),
        zip([1], [2]),
        map(str, [1]),
        enumerate("ab"),
        (x for x in "ab"),
        io.StringIO("a\nb"),
    ):
        assert is_used_up_by_a_loop(items) is True, items


def test_asking_takes_nothing_out():
    items = (x for x in [1, 2, 3])
    is_used_up_by_a_loop(items)
    assert list(items) == [1, 2, 3]


def test_shares_of_a_list():
    numbers = [2.0, 5.0, 1.0]
    assert shares(numbers) == [0.25, 0.625, 0.125] and numbers == [2.0, 5.0, 1.0]


def test_shares_of_what_can_be_walked_through_once():
    assert shares(x for x in (1, 3)) == [0.25, 0.75]
    assert shares(map(float, io.StringIO("1\n1\n2\n"))) == [0.25, 0.25, 0.5]


def test_shares_of_a_set_and_of_the_values_of_a_dict():
    assert sorted(shares({1, 4})) == [0.2, 0.8] and shares(
        {"a": 3, "b": 1}.values()
    ) == [0.75, 0.25]


def test_no_numbers_have_no_shares():
    assert shares([]) == [] and shares(iter([])) == []
