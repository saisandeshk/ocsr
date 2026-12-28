import numpy as np
import pytest
from solution import translate

A, B = np.arange(6.0).reshape(2, 3), np.ones((3, 3))


def test_a_plain_name_is_replaced():
    result = translate({"norm.weight": A}, [("norm.weight", "ln.gamma", None)])
    assert list(result) == ["ln.gamma"]
    np.testing.assert_array_equal(result["ln.gamma"], A)


def test_the_number_of_the_layer_goes_along():
    weights = {f"layers.{i}.w1": A + i for i in (0, 3, 12)}
    result = translate(weights, [("layers.{}.w1", "model.layers.{}.gate", None)])
    assert list(result) == [
        "model.layers.0.gate",
        "model.layers.3.gate",
        "model.layers.12.gate",
    ]
    np.testing.assert_array_equal(result["model.layers.12.gate"], A + 12)


def test_an_array_can_be_turned_around():
    result = translate({"w": A}, [("w", "W", np.transpose)])
    np.testing.assert_array_equal(result["W"], A.T)


def test_one_array_can_become_several():
    joined = np.arange(12.0).reshape(6, 2)
    result = translate(
        {"h.4.qkv": joined}, [("h.{}.qkv", ["b.{}.q", "b.{}.k", "b.{}.v"], None)]
    )
    assert list(result) == ["b.4.q", "b.4.k", "b.4.v"]
    np.testing.assert_array_equal(result["b.4.k"], joined[2:4])


def test_the_change_comes_before_the_cut():
    result = translate({"kv": A}, [("kv", ["k", "v", "x"], np.transpose)])
    np.testing.assert_array_equal(result["v"], A.T[1:2])


def test_a_name_without_a_rule_is_an_error():
    with pytest.raises(ValueError, match="h.0.extra"):
        translate({"w": A, "h.0.extra": B}, [("w", "W", None)])


def test_a_rule_without_a_name_is_an_error():
    with pytest.raises(ValueError, match="w9"):
        translate({"w1": A}, [("w1", "a", None), ("w9", "b", None)])


def test_the_whole_name_has_to_fit():
    rules = [("h.{}.w1", "b.{}", None)]
    for name in ("h.0.w10", "xh.0.w1", "h.0.w1.bias", "h..w1", "h.a.w1"):
        with pytest.raises(ValueError):
            translate({"h.1.w1": A, name: A}, rules)


def test_a_point_is_a_point():
    with pytest.raises(ValueError):
        translate({"a.b": A, "aXb": A}, [("a.b", "c", None)])


def test_the_same_new_name_twice_is_an_error():
    with pytest.raises(ValueError, match="same"):
        translate({"a": A, "b": B}, [("a", "same", None), ("b", "same", None)])


def test_the_old_weights_stay_as_they_were():
    weights = {"w": A.copy()}
    translate(weights, [("w", "W", lambda x: x * 2)])
    np.testing.assert_array_equal(weights["w"], A)
