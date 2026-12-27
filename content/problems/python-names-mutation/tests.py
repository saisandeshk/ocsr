from _load import load_solution

_module = load_solution(__file__)
centered = _module.centered
center = _module.center


def test_a_new_list_around_0():
    assert centered([2.0, 4.0, 9.0]) == [-3.0, -1.0, 4.0]


def test_the_old_list_stays_as_it_is():
    values = [2.0, 4.0, 9.0]
    centered(values)
    assert values == [2.0, 4.0, 9.0]


def test_the_list_itself_is_changed():
    values = [2.0, 4.0, 9.0]
    center(values)
    assert values == [-3.0, -1.0, 4.0]


def test_every_other_name_sees_the_change():
    values = [1.0, 3.0]
    same, inside = values, {"data": values}
    center(values)
    assert same is values and same == [-1.0, 1.0] and inside["data"] == [-1.0, 1.0]


def test_the_change_is_all_that_it_returns():
    assert center([1.0, 2.0]) is None


def test_the_mean_is_that_of_the_old_numbers():
    values = [10.0, 0.0, 0.0, 0.0, 0.0]
    center(values)
    assert values == [8.0, -2.0, -2.0, -2.0, -2.0]


def test_an_empty_list():
    empty = []
    assert centered(empty) == [] and centered(empty) is not empty
    assert center(empty) is None and empty == []


def test_a_mean_of_0_already_and_still_a_new_list():
    values = [-1.0, 1.0]
    got = centered(values)
    assert got == values and got is not values


def test_whole_numbers_are_taken_too():
    values = [1, 2]
    assert centered(values) == [-0.5, 0.5]
    center(values)
    assert values == [-0.5, 0.5]
