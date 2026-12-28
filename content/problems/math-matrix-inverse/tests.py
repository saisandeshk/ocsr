import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
area = _module.area
area_factor = _module.area_factor
undo = _module.undo

SHAPE = np.array([[0.0, 0.0], [4.0, 1.0], [5.0, 4.0], [2.0, 6.0], [-1.0, 3.0]])


def some(n, seed=0):
    return np.random.default_rng(seed).normal(size=(n, 2, 2))


def test_a_stretch_along_both_axes():
    got = area_factor(np.array([[3, 0], [0, 5]]))
    assert got == 15 and isinstance(got, float)


def test_a_turn_keeps_every_area():
    for angle in (0.3, 2.0, 5.5):
        turn = np.array(
            [[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]]
        )
        assert np.isclose(area_factor(turn), 1)


def test_a_mirror_turns_the_plane_over():
    assert np.isclose(area_factor(np.array([[-1, 0], [0, 1]])), -1)


def test_agrees_with_the_formula():
    for A in some(30):
        assert np.isclose(area_factor(A), A[0, 0] * A[1, 1] - A[0, 1] * A[1, 0])


def test_the_factor_holds_for_another_shape_too():
    for A in some(10, seed=1):
        assert np.isclose(area(SHAPE @ A.T), area_factor(A) * area(SHAPE))


def test_an_inverse_by_hand():
    assert np.allclose(undo(np.array([[2, 1], [4, 3]])), [[1.5, -0.5], [-2, 1]])


def test_there_and_back_again():
    for A in some(30, seed=2):
        assert np.allclose(SHAPE @ A.T @ undo(A).T, SHAPE)


def test_a_tiny_map_can_be_undone():
    assert np.allclose(undo(1e-5 * np.eye(2)), 1e5 * np.eye(2))


def test_what_is_pressed_onto_a_line_has_no_way_back():
    for A in ([[1, 2], [2, 4]], [[0, 3], [0, 7]], [[0, 0], [0, 0]]):
        assert area_factor(np.array(A)) == 0
        with pytest.raises(ValueError):
            undo(np.array(A))
