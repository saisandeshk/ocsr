import ast
import inspect

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
compute_rope_angles, apply_rope = _module.compute_rope_angles, _module.apply_rope


def test_angles_by_hand():
    # The speeds for 4 numbers are 10000^0 = 1 and 10000^(-1/2) = 1/100.
    assert np.allclose(compute_rope_angles(3, 4), [[0, 0], [1, 0.01], [2, 0.02]])


def test_the_slowest_pair_of_a_large_vector():
    angles = compute_rope_angles(5, 64)
    assert angles.shape == (5, 32)
    assert np.allclose(angles[1, [0, 16, 31]], [1, 0.01, 10000 ** (-62 / 64)])


def test_position_zero_is_not_turned():
    x = np.arange(6.0)[None]
    assert np.allclose(apply_rope(x, compute_rope_angles(1, 6)), x)


def test_quarter_turns_by_hand():
    # (1, 2) by 90 degrees is (-2, 1), and (3, 4) by 180 degrees is (-3, -4).
    got = apply_rope(np.array([[1.0, 2.0, 3.0, 4.0]]), np.array([[np.pi / 2, np.pi]]))
    assert np.allclose(got, [[-2, 1, -3, -4]])


def test_each_row_has_its_own_angles():
    x = np.ones((3, 2))
    got = apply_rope(x, np.array([[0.0], [np.pi / 2], [np.pi]]))
    assert np.allclose(got, [[1, 1], [-1, 1], [-1, -1]])


def test_the_same_as_complex_numbers():
    rng = np.random.default_rng(0)
    x, angles = rng.normal(size=(7, 6)), compute_rope_angles(7, 6)
    z = (x[:, 0::2] + 1j * x[:, 1::2]) * np.exp(1j * angles)
    got = apply_rope(x, angles)
    assert np.allclose(got[:, 0::2], z.real) and np.allclose(got[:, 1::2], z.imag)


def test_batch_and_heads_in_front():
    rng = np.random.default_rng(1)
    x, angles = rng.normal(size=(2, 3, 5, 4)), compute_rope_angles(5, 4)
    got = apply_rope(x, angles)
    assert got.shape == x.shape
    for b in range(2):
        for h in range(3):
            assert np.allclose(got[b, h], apply_rope(x[b, h], angles))


def test_the_length_of_a_vector_stays():
    x = np.random.default_rng(2).normal(size=(9, 8))
    got = apply_rope(x, compute_rope_angles(9, 8))
    assert np.allclose((got**2).sum(axis=1), (x**2).sum(axis=1))


def test_only_the_distance_counts():
    rng = np.random.default_rng(3)
    q, k, angles = rng.normal(size=8), rng.normal(size=8), compute_rope_angles(50, 8)
    scores = (
        apply_rope(np.tile(q, (50, 1)), angles)
        @ apply_rope(np.tile(k, (50, 1)), angles).T
    )
    for distance in range(-49, 50):
        along = np.diagonal(scores, distance)
        assert np.allclose(along, along[0])
    assert not np.isclose(scores[3, 0], scores[10, 0])


def test_the_dtype_is_kept_and_the_input_unchanged():
    x = np.random.default_rng(4).normal(size=(3, 4)).astype(np.float32)
    keep = x.copy()
    got = apply_rope(x, compute_rope_angles(3, 4))
    assert got.dtype == np.float32 and np.array_equal(x, keep)


def test_no_loops_are_used():
    for f in (compute_rope_angles, apply_rope):
        nodes = ast.walk(ast.parse(inspect.getsource(f)))
        assert not any(
            isinstance(n, (ast.For, ast.While, ast.ListComp, ast.GeneratorExp))
            for n in nodes
        )
