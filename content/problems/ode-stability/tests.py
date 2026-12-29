import math
import random

from _load import load_solution

mod = load_solution(__file__)
slopes, rest, verdict = mod.slopes, mod.rest, mod.verdict


def linear(a, b, c, d):
    return lambda x, y: (a * x + b * y, c * x + d * y)


def pendulum(x, y):
    return y, -math.sin(x) - 0.2 * y


def rivals(x, y):
    return x * (3 - x - 2 * y), y * (2 - x - y)


def follow(f, x, y, time, h=0.01):
    """The state after some time, in small steps with the slope in the middle."""
    for _ in range(round(time / h)):
        p, q = f(x, y)
        p, q = f(x + h / 2 * p, y + h / 2 * q)
        x, y = x + h * p, y + h * q
    return x, y


def test_the_slopes_of_a_linear_system():
    (a, b), (c, d) = slopes(linear(1, 2, 3, 4), 5, -7)
    assert all(abs(u - v) < 1e-6 for u, v in zip((a, b, c, d), (1, 2, 3, 4)))


def test_the_slopes_of_a_curved_system():
    f = lambda x, y: (x * x * y, math.sin(x) + math.exp(y))
    (a, b), (c, d) = slopes(f, 1.5, 0.5)
    want = (1.5, 2.25, math.cos(1.5), math.exp(0.5))
    assert all(abs(u - v) < 1e-6 for u, v in zip((a, b, c, d), want))


def test_points_of_rest_near_a_guess():
    for guess, want in [
        ((0.1, 0.1), (0, 0)),
        ((3.1, 0.1), (3, 0)),
        ((0.1, 1.9), (0, 2)),
        ((0.9, 1.2), (1, 1)),
    ]:
        assert math.dist(rest(rivals, *guess), want) < 1e-9
    assert math.dist(rest(pendulum, 3, 0.1), (math.pi, 0)) < 1e-9


def test_the_two_positions_of_a_pendulum():
    assert verdict(pendulum, 0, 0) == "stable spiral"
    assert verdict(pendulum, math.pi, 0) == "saddle"


def test_a_pendulum_in_honey_does_not_swing():
    assert verdict(lambda x, y: (y, -math.sin(x) - 5 * y), 0, 0) == "stable"


def test_five_systems_with_known_eigenvalues():
    assert verdict(linear(-1, 0, 0, -3), 0, 0) == "stable"
    assert verdict(linear(2, 0, 7, 1), 0, 0) == "unstable"
    assert verdict(linear(0, 1, 1, 0), 0, 0) == "saddle"
    assert verdict(linear(-1, 5, -5, -1), 0, 0) == "stable spiral"
    assert verdict(linear(0.1, -2, 2, 0.1), 0, 0) == "unstable spiral"


def test_the_verdict_agrees_with_what_happens():
    rng = random.Random(0)
    seen = set()
    while len(seen) < 5 or rng.random() < 0.95:
        m = [rng.uniform(-2, 2) for _ in range(4)]
        trace, determinant = m[0] + m[3], m[0] * m[3] - m[1] * m[2]
        if (
            abs(trace) < 0.4
            or abs(determinant) < 0.3
            or abs(trace**2 - 4 * determinant) < 0.3
        ):
            continue
        curved = lambda x, y: (m[0] * x + m[1] * y + x * y, m[2] * x + m[3] * y - x * x)
        word = verdict(curved, 0, 0)
        seen.add(word)
        # Tiny pushes in many directions, followed forward and backward in time.
        # So close
        # to the point the curved terms play no role.
        pushes = [(1e-6 * math.cos(k), 1e-6 * math.sin(k)) for k in range(12)]
        ahead = [math.hypot(*follow(linear(*m), *p, 12)) for p in pushes]
        back = [math.hypot(*follow(linear(*[-v for v in m]), *p, 12)) for p in pushes]
        if word.startswith("stable"):
            assert max(ahead) < 5e-6 and min(back) > 1e-6, m
        elif word.startswith("unstable"):
            assert min(ahead) > 1e-6 and max(back) < 5e-6, m
        else:
            assert max(ahead) > 1e-6 and max(back) > 1e-6, m
        assert ("spiral" in word) == (trace**2 < 4 * determinant)
