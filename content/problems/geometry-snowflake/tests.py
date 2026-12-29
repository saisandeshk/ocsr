import copy
import math

from pytest import approx

from _load import load_solution

mod = load_solution(__file__)
refine, length, area, dimension = mod.refine, mod.length, mod.area, mod.dimension

TRIANGLE = [(0.0, 0.0), (1.0, 0.0), (0.5, math.sqrt(3) / 2)]
SQUARE = [(1.0, 1.0), (4.0, 1.0), (4.0, 4.0), (1.0, 4.0)]


def test_length_and_area_of_a_square():
    assert length(SQUARE) == approx(12) and area(SQUARE) == approx(9)


def test_area_of_a_shape_with_a_dent():
    # A square of 4 by 4 without the triangle (0, 4), (4, 4), (2, 1).
    dented = [(0, 0), (4, 0), (4, 4), (2, 1), (0, 4)]
    assert area(dented) == approx(16 - 6)
    assert length(dented) == approx(12 + 2 * math.sqrt(13))


def test_the_first_side_by_hand():
    # A side of length 3 on the x axis with the inside above: the tip points down.
    first = refine([(0.0, 0.0), (3.0, 0.0), (3.0, 3.0), (0.0, 3.0)])[:5]
    want = [(0, 0), (1, 0), (1.5, -math.sqrt(3) / 2), (2, 0), (3, 0)]
    for got, w in zip(first, want):
        assert tuple(got) == approx(w, abs=1e-12)


def test_every_new_side_is_a_third_of_the_old_one():
    corners = refine(TRIANGLE)
    assert len(corners) == 12
    for p, q in zip(corners, corners[1:] + corners[:1]):
        assert math.dist(p, q) == approx(1 / 3)


def test_the_first_star_reaches_as_far_down_as_the_triangle_does_up():
    # After one step the shape is a star with six tips on one circle.
    tips = [p for i, p in enumerate(refine(TRIANGLE)) if i % 2 == 0]
    middle = (0.5, math.sqrt(3) / 6)
    assert [math.dist(p, middle) for p in tips] == approx([1 / math.sqrt(3)] * 6)


def test_the_length_grows_by_a_third_each_time():
    corners = TRIANGLE
    for n in range(6):
        assert length(corners) == approx(3 * (4 / 3) ** n)
        assert len(corners) == 3 * 4**n
        corners = refine(corners)


def test_the_area_comes_close_to_eight_fifths():
    corners, first = TRIANGLE, math.sqrt(3) / 4
    for n in range(7):
        assert area(corners) / first == approx(8 / 5 - 3 / 5 * (4 / 9) ** n)
        corners = refine(corners)


def test_other_shapes_get_their_bumps_outside_too():
    # Each of the four bumps has the area of a triangle with sides of 1.
    assert area(refine(SQUARE)) == approx(9 + 4 * math.sqrt(3) / 4)


def test_nothing_that_is_passed_in_changes():
    corners = copy.deepcopy(TRIANGLE)
    refine(corners), length(corners), area(corners)
    assert corners == TRIANGLE


def test_dimensions_of_known_shapes():
    assert dimension(5, 5) == approx(1) and dimension(27, 3) == approx(3)
    assert 3 ** dimension(4, 3) == approx(4)
    assert dimension(3, 2) == approx(1.584962500721156)
