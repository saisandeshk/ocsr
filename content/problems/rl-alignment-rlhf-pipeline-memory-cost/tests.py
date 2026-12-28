import pytest
from solution import cheapest, memory, without

LEARNS, FROZEN = {"weights": 100, "trained": True}, {"weights": 100, "trained": False}


def test_a_model_that_learns_takes_eight_times_as_much():
    assert memory([LEARNS]) == 1600
    assert memory([FROZEN]) == 200


def test_models_of_different_sizes_add_up():
    assert (
        memory(
            [LEARNS, {"weights": 7, "trained": False}, {"weights": 1, "trained": True}]
        )
        == 1600 + 14 + 16
    )


def test_adapters_share_the_model_below_them():
    plan = [{"on": 1, "adapter": 3}, FROZEN, {"on": 1, "adapter": 5}]
    assert memory(plan) == 48 + 200 + 80


def test_a_model_can_be_left_out():
    plan = [LEARNS, FROZEN, {"weights": 10, "trained": False}]
    assert without(plan, 1) == 1620
    assert without(plan, 0) == 220
    assert len(plan) == 3


def test_an_adapter_can_be_left_out_and_its_model_cannot():
    plan = [FROZEN, {"on": 0, "adapter": 4}]
    assert without(plan, 1) == 200
    with pytest.raises(ValueError):
        without(plan, 0)


def test_the_cheapest_plan_wins():
    plans = {
        "a": [LEARNS, FROZEN],
        "b": [FROZEN, {"on": 0, "adapter": 1}],
        "c": [LEARNS],
    }
    assert cheapest(plans) == "b"


def test_among_equal_plans_the_first_wins():
    assert cheapest({"x": [LEARNS], "y": [FROZEN] * 8, "z": [LEARNS]}) == "x"
