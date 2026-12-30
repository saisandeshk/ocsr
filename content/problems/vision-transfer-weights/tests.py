import numpy as np
import pytest

from _load import load_solution

take_over = load_solution(__file__).take_over


def net(value, **shapes):
    return {
        name.replace("_", "."): np.full(shape, float(value))
        for name, shape in shapes.items()
    }


def test_arrays_that_fit_are_taken():
    weights, report = take_over(net(1, a_w=(2, 3), a_b=3), net(0, a_w=(2, 3), a_b=3))
    assert all((w == 1).all() for w in weights.values()) and list(weights) == [
        "a.w",
        "a.b",
    ]
    assert report == {
        "taken": ["a.b", "a.w"],
        "other_shape": [],
        "not_in_source": [],
        "unused": [],
    }


def test_each_name_is_reported_once():
    weights, report = take_over(
        net(1, a_w=(9, 9), h_w=(9, 5), old_w=4), net(0, a_w=(9, 9), h_w=(9, 2), n_w=1)
    )
    assert report == {
        "taken": ["a.w"],
        "other_shape": ["h.w"],
        "not_in_source": ["n.w"],
        "unused": ["old.w"],
    }
    assert (
        weights["h.w"].shape == (9, 2)
        and not weights["h.w"].any()
        and set(weights) == {"a.w", "h.w", "n.w"}
    )


def test_a_common_prefix_is_cut_off():
    weights, report = take_over(
        net(1, module_a_w=4, module_b_w=4), net(0, a_w=4, b_w=4)
    )
    assert report["taken"] == ["a.w", "b.w"] and (weights["a.w"] == 1).all()


def test_the_names_of_the_target_need_no_dot():
    _, report = take_over(net(1, module_scale=2, module_a_w=4), net(0, scale=2, a_w=4))
    assert report["taken"] == ["a.w", "scale"] and report["unused"] == []


def test_a_prefix_that_the_target_has_as_well_stays():
    weights, report = take_over(net(1, a_x=4, a_y=4), net(0, a_x=4, a_y=4, b_x=1))
    assert report["taken"] == ["a.x", "a.y"] and report["not_in_source"] == ["b.x"]


def test_only_a_prefix_of_all_names_is_cut_off():
    _, report = take_over(net(1, module_a=9, b=1), net(0, a=9, b=1), least=0.0)
    assert report["taken"] == ["b"] and report["unused"] == ["module.a"]


def test_a_shape_that_differs_in_order_does_not_fit():
    _, report = take_over(
        net(1, a_w=(2, 3), b_w=(4, 4)), net(0, a_w=(3, 2), b_w=(4, 4))
    )
    assert report["other_shape"] == ["a.w"]


def test_too_little_is_an_error_and_numbers_count():
    source, target = (
        net(1, a_b=2, c_b=2, d_b=2),
        net(0, a_b=2, c_b=2, d_b=2, big_w=(10, 10)),
    )
    with pytest.raises(ValueError):
        take_over(source, target)
    assert len(take_over(source, target, least=0.05)[1]["taken"]) == 3
    with pytest.raises(ValueError):
        take_over(net(1, x_a_w=4, y_a_w=4), net(0, a_w=4))


def test_exactly_the_least_share_is_enough():
    _, report = take_over(net(1, a_w=4), net(0, a_w=4, b_w=4), least=0.5)
    assert report["taken"] == ["a.w"]


def test_an_empty_source_changes_nothing():
    weights, report = take_over({}, net(7, a_w=2))
    assert (weights["a.w"] == 7).all() and report["not_in_source"] == ["a.w"]


def test_the_result_has_memory_of_its_own():
    source, target = net(1, a_w=4), net(0, a_w=4, b_w=1)
    weights, _ = take_over(source, target)
    weights["a.w"][:] = 5
    weights["b.w"][:] = 5
    assert (
        (source["a.w"] == 1).all()
        and (target["a.w"] == 0).all()
        and (target["b.w"] == 0).all()
    )
