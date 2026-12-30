import math

from _load import load_solution

mod = load_solution(__file__)
chords, stairs, length = mod.chords, mod.stairs, mod.length


def close(x, y, rel=1e-9):
    return math.isclose(x, y, rel_tol=rel)


def circle(t):
    return math.cos(t), math.sin(t)


def parabola(t):
    return t, t * t


# The length of y = x**2 from 0 to 1, from the antiderivative of sqrt(1 + 4 * x**2).
PARABOLA = math.sqrt(5) / 2 + math.asinh(2) / 4


def test_a_straight_line_is_exact_for_every_number():
    for n in (1, 2, 7):
        assert close(chords(lambda t: (3 * t, 4 * t), 0, 2, n), 10)
        assert close(stairs(lambda t: (3 * t, 4 * t), 0, 2, n), 14)
        assert close(length(lambda t: (3 * t, 4 * t), 0, 2, n), 10)
        assert close(chords(lambda t: (3 * t, 4 * t), 1, 4, n), 15)


def test_chords_in_a_circle_are_a_polygon():
    for n in (3, 4, 6, 50):
        assert close(chords(circle, 0, math.tau, n), 2 * n * math.sin(math.pi / n))


def test_the_stairs_never_get_shorter():
    for n in (1, 5, 50, 500):
        assert close(stairs(circle, 0, math.pi / 2, n), 2)
        assert close(stairs(lambda t: (t, t), 0, 1, n), 2)


def test_chords_grow_toward_the_length():
    values = [chords(parabola, 0, 1, 2**k) for k in range(10)]
    assert all(x < y < PARABOLA for x, y in zip(values, values[1:]))
    # Twice as many chords leave a quarter of the error.
    errors = [PARABOLA - x for x in values[4:]]
    assert all(3.9 < e / f < 4.1 for e, f in zip(errors, errors[1:]))


def test_the_combination_is_much_better():
    assert close(length(parabola, 0, 1, 200), PARABOLA, rel=1e-10)
    assert close(length(circle, 0, math.pi, 200), math.pi, rel=1e-10)
    assert abs(length(circle, 0, 1, 10) - 1) < 1e-3 * abs(chords(circle, 0, 1, 20) - 1)


def test_a_helix_in_space_and_a_curve_in_four_dimensions():
    def helix(t):
        return 3 * math.cos(t), 3 * math.sin(t), 4 * t

    assert close(length(helix, 0, 10, 500), 50)
    assert close(stairs(helix, 0, math.pi / 2, 20), 6 + 2 * math.pi)
    assert close(
        length(lambda t: (*circle(t), *circle(2 * t)), 0, 1, 300), math.sqrt(5)
    )


def test_the_speed_does_not_matter():
    slow = length(parabola, 0, 1, 500)
    fast = length(lambda t: parabola(math.sin(t)), 0, math.pi / 2, 500)
    assert close(slow, fast)


def test_the_curve_is_not_called_too_often():
    calls = []

    def counted(t):
        calls.append(t)
        return circle(t)

    length(counted, 0, 1, 50)
    assert len(calls) <= 101 and max(calls) == 1 and min(calls) == 0
