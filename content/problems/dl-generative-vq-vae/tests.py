import numpy as np

from _load import load_solution

mod = load_solution(__file__)
quantize, gradients = mod.quantize, mod.gradients


def test_the_nearest_entry_and_its_number():
    codebook = np.array([[0.0, 0.0], [10.0, 0.0], [0.0, 3.0]])
    idx, e = quantize(np.array([[6.0, 0.0], [0.0, 2.0], [1.0, 1.0]]), codebook)
    assert idx.tolist() == [1, 2, 0] and np.issubdtype(idx.dtype, np.integer)
    assert np.array_equal(e, [[10, 0], [0, 3], [0, 0]])


def test_equally_near_entries_give_the_lower_number():
    idx, _ = quantize(np.array([[1.0]]), np.array([[5.0], [2.0], [0.0], [2.0]]))
    assert idx.tolist() == [1]


def test_many_vectors_as_with_loops():
    rng = np.random.default_rng(0)
    z, codebook = rng.normal(size=(40, 5)), rng.normal(size=(9, 5))
    idx, e = quantize(z, codebook)
    want = [min(range(9), key=lambda k: np.linalg.norm(v - codebook[k])) for v in z]
    assert idx.tolist() == want and np.array_equal(e, codebook[want])


def test_the_direction_counts_less_than_the_distance():
    # The first entry points the same way, and the second one is nearer.
    assert quantize(np.array([[1.0, 1.0]]), np.array([[9.0, 9.0], [1.0, -0.5]]))[
        0
    ].tolist() == [1]


def test_the_slope_of_the_decoder_goes_to_the_vectors_only():
    codebook = np.array([[1.0, 2.0], [3.0, 4.0]])
    grad_e = np.array([[5.0, -6.0]])
    # The vector lies on its entry, so the two other terms are silent.
    grad_z, grad_codebook = gradients(codebook[1:], codebook, np.array([1]), grad_e)
    assert np.allclose(grad_z, grad_e) and np.allclose(grad_codebook, 0)


def test_the_two_terms_by_hand():
    z, codebook = np.array([[3.0], [1.0]]), np.array([[2.0], [100.0]])
    grad_z, grad_codebook = gradients(
        z, codebook, np.array([0, 0]), np.zeros((2, 1)), beta=0.5
    )
    # 2 * (3 - 2) / 2 = 1 and 2 * (1 - 2) / 2 = -1. For the entry they cancel.
    assert np.allclose(grad_z, [[0.5], [-0.5]]) and np.allclose(grad_codebook, 0)


def test_an_entry_collects_from_all_that_chose_it():
    rng = np.random.default_rng(1)
    z, codebook, grad_e = (
        rng.normal(size=(12, 3)),
        rng.normal(size=(4, 3)) * 0.5,
        rng.normal(size=(12, 3)),
    )
    codebook[2] = 50.0  # nobody comes here
    idx, _ = quantize(z, codebook)
    grad_z, grad_codebook = gradients(z, codebook, idx, grad_e, beta=0.7)
    assert np.allclose(grad_codebook[2], 0)
    h = 1e-6
    for k in range(4):
        for d in range(3):
            step = np.zeros_like(codebook)
            step[k, d] = h
            # With the choice held still, the loss of the codebook is a plain
            # mean of squares.
            up, down = (np.mean((z - (codebook + s)[idx]) ** 2) for s in (step, -step))
            assert np.isclose(grad_codebook[k, d], (up - down) / (2 * h), atol=1e-7)
    assert np.allclose(grad_z, grad_e + 0.7 * 2 * (z - codebook[idx]) / 36)


def test_following_the_slopes_brings_the_entries_to_the_vectors():
    rng = np.random.default_rng(2)
    middles = np.array([[5.0, 5.0], [-5.0, 0.0]])
    z = middles[np.arange(200) % 2] + rng.normal(size=(200, 2)) * 0.3
    codebook = np.array([[1.0, 1.0], [-1.0, 0.0]])
    for _ in range(200):
        idx, _ = quantize(z, codebook)
        codebook = codebook - 0.3 * gradients(z, codebook, idx, np.zeros_like(z))[1]
    assert np.allclose(codebook, [z[::2].mean(axis=0), z[1::2].mean(axis=0)], atol=1e-3)


def test_the_arrays_stay_as_they_were():
    rng = np.random.default_rng(3)
    z, codebook, grad_e = (
        rng.normal(size=(5, 2)),
        rng.normal(size=(3, 2)),
        rng.normal(size=(5, 2)),
    )
    before = [v.copy() for v in (z, codebook, grad_e)]
    gradients(z, codebook, quantize(z, codebook)[0], grad_e)
    assert all(np.array_equal(a, b) for a, b in zip((z, codebook, grad_e), before))
