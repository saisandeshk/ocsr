import math

import numpy as np
import pytest
from _load import load_solution

_module = load_solution(__file__)
sample_params = _module.sample_params
random_search = _module.random_search


def draws(where, n=3000):
    rng = np.random.default_rng(0)
    return [sample_params({"x": where}, rng)["x"] for _ in range(n)]


def test_one_item_of_a_list():
    got = draws(["a", "b", "c", "d"])
    assert set(got) == {"a", "b", "c", "d"} and all(
        abs(got.count(x) / 3000 - 0.25) < 0.04 for x in "abcd"
    )


def test_items_come_out_as_they_are():
    items = [None, 3, "auto", (1, 2)]
    assert all(any(x is item for item in items) for x in draws(items, 50))


def test_a_number_between_two_limits():
    got = np.array(draws(("uniform", 2.0, 6.0)))
    assert (
        got.min() >= 2
        and got.max() <= 6
        and abs(got.mean() - 4) < 0.1
        and len(set(got)) == 3000
    )


def test_every_power_of_ten_gets_its_share():
    got = np.array(draws(("log", 1e-4, 1e-1)))
    assert got.min() >= 1e-4 * (1 - 1e-9) and got.max() <= 1e-1 * (1 + 1e-9)
    assert all(
        abs(np.mean((got >= lo) & (got < 10 * lo)) - 1 / 3) < 0.04
        for lo in (1e-4, 1e-3, 1e-2)
    )


def test_the_draws_follow_the_rules():
    space = {
        "rate": ("log", 0.001, 1.0),
        "depth": [2, 4, 8],
        "drop": ("uniform", 0.0, 0.5),
    }
    rng = np.random.default_rng(5)
    want = {
        "rate": math.exp(rng.uniform(math.log(0.001), math.log(1.0))),
        "depth": [2, 4, 8][rng.integers(3)],
        "drop": rng.uniform(0.0, 0.5),
    }
    got = sample_params(space, np.random.default_rng(5))
    assert got.keys() == want.keys() and got["depth"] == want["depth"]
    assert math.isclose(got["rate"], want["rate"]) and math.isclose(
        got["drop"], want["drop"]
    )


def test_an_unknown_kind_is_an_error():
    with pytest.raises(ValueError):
        sample_params({"x": ("normal", 0, 1)}, np.random.default_rng(0))


def test_the_best_of_all_draws():
    found = random_search(
        {"x": ("uniform", 0.0, 10.0)}, 300, lambda p: -((p["x"] - 7) ** 2), seed=1
    )
    assert abs(found["best_params"]["x"] - 7) < 0.2 and len(found["all_scores"]) == 300
    assert found["best_score"] == max(score for _, score in found["all_scores"])


def test_of_equal_scores_the_first_draw_wins():
    found = random_search({"x": ("uniform", 0.0, 1.0)}, 5, lambda p: 1.0, seed=4)
    assert found["best_params"] == found["all_scores"][0][0]


def test_every_round_draws_something_new():
    found = random_search({"x": ("uniform", 0.0, 1.0)}, 20, lambda p: p["x"], seed=2)
    assert len({p["x"] for p, _ in found["all_scores"]}) == 20


def test_a_seed_gives_the_same_search():
    space = {"x": ("uniform", 0.0, 1.0), "y": [1, 2, 3]}
    a, b = (
        random_search(space, 10, lambda p: p["x"] + p["y"], seed=3) for _ in range(2)
    )
    assert a == b


def test_a_training_that_failed_never_wins():
    found = random_search(
        {"x": [1, 2]}, 20, lambda p: math.nan if p["x"] == 2 else 0.0, seed=0
    )
    assert found["best_params"] == {"x": 1}


def test_a_function_that_empties_its_dict_does_no_harm():
    found = random_search({"x": [4]}, 2, lambda p: p.pop("x"), seed=0)
    assert found["best_params"] == {"x": 4} and found["all_scores"] == [
        ({"x": 4}, 4),
        ({"x": 4}, 4),
    ]
