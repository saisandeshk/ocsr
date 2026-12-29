import math
import random

from _load import load_solution

mod = load_solution(__file__)
third_side, angles, third_sides = mod.third_side, mod.angles, mod.third_sides


def close(x, y):
    return math.isclose(x, y, rel_tol=1e-9)


def measured(rng):
    """Three random points, with sides and angles measured from the coordinates."""
    while True:
        p = [(rng.uniform(-5, 5), rng.uniform(-5, 5)) for _ in range(3)]
        sides = [math.dist(p[(i + 1) % 3], p[(i + 2) % 3]) for i in range(3)]
        corners = []
        for i in range(3):
            (x, y), (x1, y1), (x2, y2) = p[i], p[(i + 1) % 3], p[(i + 2) % 3]
            turn = math.atan2(y1 - y, x1 - x) - math.atan2(y2 - y, x2 - x)
            turn = abs(math.degrees(turn))
            corners.append(min(turn, 360 - turn))
        if min(corners) > 5 and abs(sides[0] - sides[1]) > 0.01:
            return sides, corners


def test_a_right_angle_is_the_theorem_of_pythagoras():
    assert close(third_side(3, 4, 90), 5) and close(third_side(5, 12, 90), 13)


def test_an_equilateral_triangle():
    assert close(third_side(2, 2, 60), 2)
    assert all(close(x, 60) for x in angles(2, 2, 2))


def test_an_obtuse_angle():
    assert close(third_side(1, 1, 120), math.sqrt(3))
    alpha, beta, gamma = angles(1, 1, math.sqrt(3))
    assert close(alpha, 30) and close(beta, 30) and close(gamma, 120)


def test_measured_triangles_agree():
    rng = random.Random(0)
    for _ in range(200):
        (a, b, c), (alpha, beta, gamma) = measured(rng)
        assert close(third_side(a, b, gamma), c) and close(third_side(b, c, alpha), a)
        assert all(map(close, angles(a, b, c), (alpha, beta, gamma)))


def test_two_triangles_with_the_same_three_numbers():
    found = third_sides(4, 7, 30)
    assert len(found) == 2 and found[0] < found[1]
    for c in found:
        assert close(third_side(7, c, 30), 4)


def test_one_triangle_if_the_opposite_side_is_longer():
    assert len(third_sides(8, 7, 30)) == 1 and close(third_sides(5, 4, 90)[0], 3)
    assert len(third_sides(8, 7, 120)) == 1


def test_no_triangle_if_the_side_is_too_short():
    assert third_sides(3, 7, 30) == []
    # Behind an obtuse angle there has to be the longest side.
    assert third_sides(6, 7, 120) == []


def test_all_answers_are_found_and_each_is_right():
    rng = random.Random(1)
    numbers = set()
    for _ in range(300):
        (a, b, c), (alpha, _, _) = measured(rng)
        found = third_sides(a, b, alpha)
        numbers.add(len(found))
        assert any(math.isclose(c, x, rel_tol=1e-6) for x in found)
        assert found == sorted(found) and all(x > 0 for x in found)
        # The second answer: the middle of both is the foot of the perpendicular.
        if a < b:
            foot = b * math.cos(math.radians(alpha))
            assert len(found) == 2 and close(sum(found), 2 * foot)
        else:
            assert len(found) == 1
    assert numbers == {1, 2}
