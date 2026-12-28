import copy

import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
init_linear_params, linear_forward = _module.init_linear_params, _module.linear_forward


def record(data, device="cpu", requires_grad=False):
    return {
        "data": np.array(data, dtype=np.float32),
        "device": device,
        "requires_grad": requires_grad,
    }


def layer(**how):
    """Three features in, two out."""
    return {"W": record([[1, 0], [0, 1], [1, 1]], **how), "b": record([10, 20], **how)}


def test_the_parameters_have_their_shapes_and_type():
    params = init_linear_params(np.random.default_rng(0), 3, 5, device="cuda:0")
    assert set(params) == {"W", "b"}
    for name, shape in (("W", (3, 5)), ("b", (5,))):
        assert params[name]["data"].shape == shape
        assert params[name]["data"].dtype == np.float32
        assert params[name]["device"] == "cuda:0"
        assert params[name]["requires_grad"] is True


def test_the_bias_starts_at_zero():
    assert np.array_equal(
        init_linear_params(np.random.default_rng(0), 3, 5)["b"]["data"], np.zeros(5)
    )


def test_the_size_of_the_weights_follows_from_the_inputs():
    # With 200 in and 800 out, sqrt(2 / in) is 0.1. By the outputs it would be 0.05.
    W = init_linear_params(np.random.default_rng(0), 200, 800)["W"]["data"]
    assert abs(W.std() - 0.1) < 0.001
    assert abs(W.mean()) < 0.001


def test_the_weights_come_from_one_call_of_the_generator():
    want = (
        np.random.default_rng(7).normal(0.0, np.sqrt(2 / 4), (4, 3)).astype(np.float32)
    )
    assert np.array_equal(
        init_linear_params(np.random.default_rng(7), 4, 3)["W"]["data"], want
    )


def test_two_examples_by_hand():
    got = linear_forward(record([[1, 2, 3], [4, 5, 6]]), layer())
    assert np.allclose(got["data"], [[14, 25], [20, 31]])
    assert got["data"].dtype == np.float32
    assert got["device"] == "cpu"


def test_a_layer_that_was_made_can_be_used():
    params = init_linear_params(np.random.default_rng(0), 5, 3)
    x = record(np.random.default_rng(1).normal(size=(4, 5)))
    got = linear_forward(x, params)["data"]
    assert got.shape == (4, 3)
    assert np.allclose(
        got[2, 1], (x["data"][2] * params["W"]["data"][:, 1]).sum(), atol=1e-6
    )


@pytest.mark.parametrize("who", ["x", "W", "b", None])
def test_one_that_requires_a_gradient_is_enough(who):
    x, params = record([[1, 2, 3]]), layer()
    if who:
        {"x": x, **params}[who]["requires_grad"] = True
    assert linear_forward(x, params)["requires_grad"] is (who is not None)


@pytest.mark.parametrize("who", ["x", "W", "b"])
def test_one_on_another_device_is_refused(who):
    x, params = record([[1, 2, 3]]), layer()
    {"x": x, **params}[who]["device"] = "cuda:0"
    with pytest.raises(ValueError):
        linear_forward(x, params)


def test_a_wrong_number_of_features_is_named():
    with pytest.raises(ValueError) as error:
        linear_forward(record([[1, 2, 3, 4]]), layer())
    assert "4" in str(error.value)
    assert "3" in str(error.value)


def test_nothing_that_goes_in_is_changed():
    x, params = record([[1, 2, 3]]), layer(requires_grad=True)
    before = copy.deepcopy((x, params))
    linear_forward(x, params)
    for now, then in zip((x, *params.values()), (before[0], *before[1].values())):
        assert np.array_equal(now["data"], then["data"])
        assert (now["device"], now["requires_grad"]) == (
            then["device"],
            then["requires_grad"],
        )
