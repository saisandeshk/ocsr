import math
import random

from _load import load_solution

mod = load_solution(__file__)
step, ground, opposite_depth = mod.step, mod.ground, mod.opposite_depth


def close(p, q, tol=1e-9):
    return all(abs(a - b) <= tol for a, b in zip(p, q, strict=True))


def test_one_step_by_hand():
    u = [0, 8, 0, 4]
    assert close(step(u, 0.25), [0, 4, 3, 4])
    assert u == [0, 8, 0, 4]


def test_a_straight_line_does_not_change():
    u = [3.0 * i - 5 for i in range(20)]
    assert close(step(u, 0.5), u) and close(step([1.0, 2.0], 0.3), [1, 2])


def test_a_sine_shrinks_by_a_known_factor():
    # sin(a - b) + sin(a + b) = 2 * sin(a) * cos(b), so the shape stays the same.
    m, r = 24, 0.37
    for waves in (1, 3, 10):
        b = math.pi * waves / m
        u = [math.sin(b * i) for i in range(m + 1)]
        factor = 1 + 2 * r * (math.cos(b) - 1)
        assert close(step(u, r), [factor * x for x in u])


def test_nothing_gets_warmer_than_its_neighbors():
    rng = random.Random(0)
    for _ in range(50):
        u = [rng.uniform(-9, 9) for _ in range(12)]
        new = step(u, rng.uniform(0.01, 0.5))
        for i in range(1, 11):
            assert (
                min(u[i - 1 : i + 2]) - 1e-9 <= new[i] <= max(u[i - 1 : i + 2]) + 1e-9
            )


def test_too_long_steps_explode():
    bump = lambda k: 1.0 if k == 0 else 0.0
    assert max(map(abs, ground(bump, 30, 0.6, 400))) > 1e6
    assert max(map(abs, ground(bump, 30, 0.5, 400))) < 1


def test_two_steps_into_the_ground_by_hand():
    # 8, 0, 0, 0 becomes 8, 2, 0, 0. Then the top is set to 16:
    # 2 + (16 - 4 + 0) / 4 = 5, and 0 + (2 - 0 + 0) / 4 = 0.5.
    surface = [8, 16].__getitem__
    assert close(ground(surface, 4, 0.25, 1), [8, 2, 0, 0])
    assert close(ground(surface, 4, 0.25, 2), [16, 5, 0.5, 0])


def test_no_step_leaves_zeros():
    assert list(ground(lambda k: 5.0, 4, 0.5, 0)) == [0, 0, 0, 0]


def test_a_constant_surface_ends_in_a_straight_line():
    u = ground(lambda k: 10.0, 11, 0.5, 2000)
    assert close(u, [10 - i for i in range(11)], tol=1e-6)


def test_the_wave_of_the_seasons():
    n, r = 1200, 0.45
    u = ground(lambda k: math.cos(math.tau * k / n), 130, r, 4 * n + 1)
    # In the grid the wave is exp(i * w * t) * q**z. One step multiplies it by
    # exp(i * w) = 1 + r * (q - 2 + 1 / q), which gives q.
    p = 2 + (complex(math.cos(math.tau / n), math.sin(math.tau / n)) - 1) / r
    q = (p - (p * p - 4) ** 0.5) / 2
    turned = complex(math.cos(math.tau / n), math.sin(math.tau / n))
    want = [(q**i * turned).real for i in range(1, 60)]
    assert close(u[1:60], want, tol=2e-3)


def test_the_depth_of_the_opposite_season():
    # In the grid, with r = D and layers of thickness 1, winter meets summer there.
    n, r = 1200, 0.45
    depth = opposite_depth(r, n)
    u = ground(lambda k: math.cos(math.tau * k / n), 160, r, 5 * n + 1)
    i = round(depth)
    assert math.isclose(u[i], -math.exp(-math.pi), rel_tol=0.05)


def test_four_times_the_period_goes_twice_as_deep():
    assert math.isclose(opposite_depth(2, 12), 2 * opposite_depth(2, 3))
    assert math.isclose(opposite_depth(5e-7, 31_557_600), 7.0406, rel_tol=1e-4)
