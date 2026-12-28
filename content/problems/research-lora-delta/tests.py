import numpy as np

from _load import load_solution

_module = load_solution(__file__)
lora_delta, extract_lora = _module.lora_delta, _module.extract_lora


def _random(*shape, seed=0):
    return np.random.default_rng(seed).normal(size=shape)


def test_the_update_by_hand():
    # Rank 1 and alpha 2: twice the product of the column (3, 4) with the row (1, 0).
    assert np.allclose(
        lora_delta(np.array([[1.0, 0]]), np.array([[3.0], [4]]), 2.0, 1),
        [[6, 0], [8, 0]],
    )


def test_the_scale_is_alpha_divided_by_the_rank():
    A, B = _random(4, 5), _random(3, 4, seed=1)
    got = lora_delta(A, B, 2, 4)
    assert got.shape == (3, 5)
    assert np.allclose(got, 0.5 * B @ A)


def test_an_update_of_low_rank_is_caught_completely():
    for out, inputs in ((3, 7), (7, 3), (5, 5)):
        update = _random(out, 2, seed=2) @ _random(2, inputs, seed=3)
        A, B = extract_lora(update, 2, 16)
        assert A.shape == (2, inputs) and B.shape == (out, 2)
        assert np.allclose(lora_delta(A, B, 16, 2), update)


def test_the_error_is_what_the_small_singular_values_leave():
    update = _random(6, 8, seed=4)
    sigma = np.linalg.svd(update, compute_uv=False)
    for r in (1, 3, 5, 6):
        A, B = extract_lora(update, r, 1.0)
        error = np.linalg.norm(update - lora_delta(A, B, 1.0, r))
        assert np.isclose(error, np.sqrt((sigma[r:] ** 2).sum()), atol=1e-10)


def test_nothing_nearby_is_better():
    update = _random(4, 5, seed=5)
    A, B = extract_lora(update, 2, 3.0)
    best = np.linalg.norm(update - lora_delta(A, B, 3.0, 2))
    for seed in range(20):
        other = lora_delta(
            A + 0.05 * _random(2, 5, seed=seed),
            B + 0.05 * _random(4, 2, seed=100 + seed),
            3.0,
            2,
        )
        assert np.linalg.norm(update - other) > best


def test_both_matrices_are_equally_large():
    A, B = extract_lora(_random(9, 4, seed=6), 3, 7.0)
    assert np.isclose((A**2).sum(), (B**2).sum())


def test_the_arrays_stay_as_they_were():
    update = _random(3, 4, seed=7)
    before = update.copy()
    A, B = extract_lora(update, 2, 4.0)
    parts = A.copy(), B.copy()
    lora_delta(A, B, 4.0, 2)
    assert np.array_equal(update, before)
    assert np.array_equal(A, parts[0]) and np.array_equal(B, parts[1])
