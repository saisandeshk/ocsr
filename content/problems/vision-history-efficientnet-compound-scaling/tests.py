import math

from _load import load_solution

mod = load_solution(__file__)
compound_scale, scale_network, work = mod.compound_scale, mod.scale_network, mod.work


def test_the_factors_are_powers():
    assert compound_scale(0) == (1, 1, 1)
    assert all(
        math.isclose(a, b) for a, b in zip(compound_scale(2), (1.44, 1.21, 1.3225))
    )
    assert all(
        math.isclose(a, b) for a, b in zip(compound_scale(3, 2, 1, 0.5), (8, 1, 0.125))
    )
    assert math.isclose(compound_scale(0.5)[0], math.sqrt(1.2))


def test_nothing_changes_at_zero():
    stages = [(1, 16, 2), (3, 80, 16), (7, 1280, 32)]
    new, side = scale_network(stages, 224, 0)
    assert [tuple(s) for s in new] == stages and side == 224


def test_layers_are_rounded_up():
    new, _ = scale_network([(1, 8, 1), (5, 8, 1), (10, 8, 1)], 32, 1)
    assert [s[0] for s in new] == [2, 6, 12]


def test_maps_are_the_nearest_multiple_of_eight():
    # Times 1.1: 26.4 is nearest to 24, 44 is halfway and goes up, 88 stays,
    # 2.2 is at least 8.
    new, _ = scale_network([(1, 24, 1), (1, 40, 1), (1, 80, 1), (1, 2, 1)], 32, 1)
    assert [s[1] for s in new] == [24, 48, 88, 8]
    assert all(isinstance(s[1], int) and isinstance(s[0], int) for s in new)


def test_the_picture_gets_sharper_and_the_reduction_stays():
    new, side = scale_network([(1, 16, 2), (1, 16, 32)], 224, 2)
    assert (
        side == round(224 * 1.3225) == 296
        and isinstance(side, int)
        and [s[2] for s in new] == [2, 32]
    )
    # 1.15 * 224 is 257.6.
    assert scale_network([(1, 16, 2)], 224, 1)[1] == 258


def test_the_work_by_hand():
    assert work([(2, 10, 1)], 5) == 2 * 9 * 100 * 25
    assert work([(2, 10, 1), (1, 20, 5)], 5) == 45000 + 9 * 400
    # The side of the map is taken as it comes: 6 / 4 = 1.5.
    assert work([(1, 2, 4)], 6) == 9 * 4 * 2.25


def test_depth_counts_once_and_the_others_twice():
    base = work([(3, 16, 4)], 64)
    assert work([(6, 16, 4)], 64) == 2 * base
    assert work([(3, 32, 4)], 64) == work([(3, 16, 4)], 128) == 4 * base


def test_each_step_about_doubles_a_large_network():
    stages = [(40, 800, 8), (60, 1600, 16)]
    for phi in (1, 2, 3):
        new, side = scale_network(stages, 1000, phi)
        assert math.isclose(
            work(new, side) / work(stages, 1000),
            (1.2 * 1.21 * 1.3225) ** phi,
            rel_tol=0.03,
        )
