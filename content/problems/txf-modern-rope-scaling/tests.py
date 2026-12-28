import numpy as np

from _load import load_solution

_module = load_solution(__file__)
scaled, ntk = _module.compute_rope_angles_scaled, _module.compute_rope_angles_ntk
_rope = load_solution("seq-embeddings-rope")
plain, apply_rope = _rope.compute_rope_angles, _rope.apply_rope


def test_all_pairs_slower_by_hand():
    # Four numbers are two pairs, with the speeds 1 and 1 / 100.
    # Everything is divided by 4.
    assert np.allclose(scaled(3, 4, 4), [[0, 0], [0.25, 0.0025], [0.5, 0.005]])


def test_a_larger_base_by_hand():
    # The base becomes 10000 * 4 ** 2 = 160000, and its root is 400.
    assert np.allclose(ntk(3, 4, 4), [[0, 0], [1, 1 / 400], [2, 2 / 400]])


def test_without_scaling_both_are_the_plain_angles():
    for function in (scaled, ntk):
        assert function(10, 6, 1).shape == (10, 3)
        assert np.allclose(function(10, 6, 1), plain(10, 6))


def test_the_new_end_gets_the_angles_of_the_old_end():
    assert np.allclose(scaled(401, 8, 4)[400], plain(101, 8)[100])
    assert np.allclose(scaled(151, 8, 1.5)[150], plain(101, 8)[100])


def test_the_two_ends_of_the_speeds():
    for dim, factor in ((4, 2), (8, 4), (64, 1.5), (128, 32)):
        ratio = ntk(2, dim, factor)[1] / plain(2, dim)[1]
        assert np.isclose(ratio[0], 1)
        assert np.isclose(ratio[-1], 1 / factor)
        assert np.all(np.diff(ratio) < 0)


def test_the_speeds_in_between():
    # Pair k is slowed down by factor ** (2 k / (dim - 2)), here 8 ** (k / 3) = 2 ** k.
    assert np.allclose(plain(2, 8)[1] / ntk(2, 8, 8)[1], [1, 2, 4, 8])


def test_a_product_still_depends_on_the_distance_alone():
    q, k = np.random.default_rng(0).normal(size=(2, 8))
    for function in (scaled, ntk):
        angles = function(40, 8, 3)
        near_the_start = apply_rope(q, angles[2]) @ apply_rope(k, angles[7])
        far_from_it = apply_rope(q, angles[31]) @ apply_rope(k, angles[36])
        assert np.isclose(near_the_start, far_from_it)
