import math

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
needed, power_of = mod.visitors_needed, mod.power_of


def test_a_known_case():
    # (1.959964 + 0.841621) ** 2 = 7.848880, times 0.1879, by 0.0001 is 14748.05.
    assert needed(0.10, 0.11) == 14749


def test_the_answer_is_rounded_up_to_a_whole_number():
    assert isinstance(needed(0.2, 0.5), int)
    # 7.848880 * (0.16 + 0.25) / 0.09 = 35.76
    assert needed(0.2, 0.5) == 36


def test_a_loss_is_found_like_a_gain():
    assert needed(0.11, 0.10) == needed(0.10, 0.11)
    assert math.isclose(power_of(500, 0.3, 0.2), power_of(500, 0.2, 0.3))


def test_half_the_lift_needs_about_four_times_as_many():
    assert 3.8 < needed(0.10, 0.105) / needed(0.10, 0.11) < 4.0


def test_more_certainty_costs_more():
    assert needed(0.10, 0.11, power=0.9) == 19744
    assert needed(0.10, 0.11, alpha=0.01) == 21945


def test_the_two_functions_are_inverse():
    for p0, p1, alpha, power in (
        (0.1, 0.11, 0.05, 0.8),
        (0.5, 0.4, 0.01, 0.95),
        (0.02, 0.03, 0.1, 0.6),
    ):
        n = needed(p0, p1, alpha, power)
        assert power_of(n, p0, p1, alpha) >= power > power_of(n - 1, p0, p1, alpha)


def test_the_power_is_what_a_simulation_finds():
    rng = np.random.default_rng(0)
    n, runs = 400, 20000
    a, b = rng.binomial(n, 0.30, runs) / n, rng.binomial(n, 0.38, runs) / n
    error = np.sqrt((a * (1 - a) + b * (1 - b)) / n)
    found = np.mean((b - a) / error > 1.959964)
    assert abs(power_of(n, 0.30, 0.38) - found) < 0.015


def test_no_effect_is_refused():
    with pytest.raises(ValueError):
        needed(0.2, 0.2)
    with pytest.raises(ValueError):
        power_of(100, 0.2, 0.2)
