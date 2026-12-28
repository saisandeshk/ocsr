import math

from _load import load_solution

_module = load_solution(__file__)
generate_param_combinations = _module.generate_param_combinations
grid_search = _module.grid_search


def test_all_combinations_with_the_last_name_fastest():
    assert generate_param_combinations({"a": [1, 2], "b": ["x", "y"]}) == [
        {"a": 1, "b": "x"},
        {"a": 1, "b": "y"},
        {"a": 2, "b": "x"},
        {"a": 2, "b": "y"},
    ]


def test_any_number_of_names():
    assert len(generate_param_combinations({k: [0, 1, 2] for k in "abcd"})) == 81
    assert generate_param_combinations({"a": [5]}) == [
        {"a": 5}
    ] and generate_param_combinations({}) == [{}]


def test_a_name_without_values_leaves_nothing():
    assert generate_param_combinations({"a": [1, 2], "b": []}) == []


def test_the_highest_score_wins():
    found = grid_search(
        {"x": [1, 2, 3], "y": [10, 20]}, lambda p: -((p["x"] - 2) ** 2) + p["y"]
    )
    assert found["best_params"] == {"x": 2, "y": 20} and found["best_score"] == 20


def test_each_combination_is_tried_once_and_in_order():
    tried = []
    found = grid_search({"x": [3, 1, 2]}, lambda p: tried.append(p["x"]) or p["x"])
    assert tried == [3, 1, 2]
    assert found["all_scores"] == [({"x": 3}, 3), ({"x": 1}, 1), ({"x": 2}, 2)]


def test_the_first_of_equally_good_ones():
    assert grid_search({"x": [1, 2, 3]}, lambda p: 7)["best_params"] == {"x": 1}


def test_scores_below_0():
    assert grid_search({"x": [5, 1, 9]}, lambda p: -p["x"])["best_params"] == {"x": 1}


def test_a_training_that_failed_never_wins():
    for order in ([1, 2, 3], [2, 1, 3], [3, 2, 1]):
        found = grid_search({"x": order}, lambda p: math.nan if p["x"] == 1 else p["x"])
        assert found["best_params"] == {"x": 3} and len(found["all_scores"]) == 3


def test_a_function_that_empties_its_dict_does_no_harm():
    found = grid_search({"x": [1, 2], "y": [3]}, lambda p: p.pop("x") + p.pop("y"))
    assert found["best_params"] == {"x": 2, "y": 3} and found["all_scores"][0] == (
        {"x": 1, "y": 3},
        4,
    )


def test_the_grid_is_left_as_it_was():
    grid = {"x": [1, 2]}
    grid_search(grid, lambda p: p["x"])
    assert grid == {"x": [1, 2]}
