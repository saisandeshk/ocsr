import numpy as np

from _load import load_solution

_module = load_solution(__file__)
sae_forward, sae_loss, unit_decoder = (
    _module.sae_forward,
    _module.sae_loss,
    _module.unit_decoder,
)


def _sae(N=7, d=3, m=8, seed=0):
    """x, W_enc, b_enc, W_dec, b_dec."""
    rng = np.random.default_rng(seed)
    return (
        rng.normal(size=(N, d)),
        rng.normal(size=(d, m)),
        rng.normal(size=m),
        rng.normal(size=(m, d)),
        rng.normal(size=d),
    )


def test_one_example_by_hand():
    # x - b_dec = [2, 1]. The scores are [2, 1, -3] + [0, -1.5, 1] = [2, -0.5, -2],
    # so only feature 0 is active.
    W_enc = np.array([[1.0, 0, -1], [0, 1, -1]])
    W_dec = np.array([[1.0, 0.5], [0, 1], [9, 9]])
    x_hat, f = sae_forward(
        np.array([[3.0, 1.0]]),
        W_enc,
        np.array([0, -1.5, 1]),
        W_dec,
        np.array([1.0, 0.0]),
    )
    assert np.allclose(f, [[2, 0, 0]]) and np.allclose(x_hat, [[3, 1]])


def test_shapes_and_signs():
    x_hat, f = sae_forward(*_sae())
    assert x_hat.shape == (7, 3) and f.shape == (7, 8)
    assert (f >= 0).all() and (f == 0).any() and (f > 0).any()


def test_the_center_costs_no_feature():
    _, W_enc, _, W_dec, b_dec = _sae()
    x_hat, f = sae_forward(b_dec[None], W_enc, np.zeros(8), W_dec, b_dec)
    assert np.allclose(f, 0) and np.allclose(x_hat, b_dec)


def test_each_example_is_treated_by_itself():
    x, *weights = _sae(seed=1)
    x_hat, f = sae_forward(x, *weights)
    for n in range(7):
        one_hat, one_f = sae_forward(x[n : n + 1], *weights)
        assert np.allclose(x_hat[n], one_hat[0]) and np.allclose(f[n], one_f[0])


def test_the_loss_by_hand():
    # Errors 1 + 4 = 5 and 0, features 3 and 4: (5 + 0.1 * 3 + 0 + 0.1 * 4) / 2.
    x, x_hat = np.array([[1.0, 2.0], [3.0, 3.0]]), np.array([[0.0, 0.0], [3.0, 3.0]])
    got = sae_loss(x, x_hat, np.array([[1.0, 2.0, 0.0], [0.0, 0.0, 4.0]]), 0.1)
    assert np.isclose(got, 2.85) and isinstance(got, float)


def test_a_perfect_copy_still_pays_for_its_features():
    x = np.ones((4, 3))
    assert np.isclose(sae_loss(x, x, np.full((4, 6), 0.5), 0.2), 0.2 * 3)
    assert sae_loss(x, x, np.full((4, 6), 0.5), 0.0) == 0


def test_the_loss_does_not_depend_on_the_number_of_examples():
    x, x_hat = np.random.default_rng(2).normal(size=(2, 5, 3))
    f = np.random.default_rng(3).uniform(size=(5, 8))
    twice = [np.concatenate([a, a]) for a in (x, x_hat, f)]
    assert np.isclose(sae_loss(x, x_hat, f, 0.3), sae_loss(*twice, 0.3))


def test_unit_rows_by_hand():
    W_enc, b_enc, W_dec = unit_decoder(
        np.array([[1.0, 2.0]]), np.array([1.0, -1.0]), np.array([[5.0], [-0.5]])
    )
    assert (
        np.allclose(W_dec, [[1], [-1]])
        and np.allclose(W_enc, [[5, 1]])
        and np.allclose(b_enc, [5, -0.5])
    )


def test_unit_rows_leave_every_copy_as_it_was():
    x, W_enc, b_enc, W_dec, b_dec = _sae(seed=4)
    want, f = sae_forward(x, W_enc, b_enc, W_dec, b_dec)
    lengths = np.sqrt((W_dec**2).sum(axis=1))
    W_enc, b_enc, W_dec = unit_decoder(W_enc, b_enc, W_dec)
    assert np.allclose((W_dec**2).sum(axis=1), 1)
    got, g = sae_forward(x, W_enc, b_enc, W_dec, b_dec)
    assert np.allclose(got, want) and np.allclose(g, f * lengths)


def test_unit_rows_take_the_trick_away():
    # Rows ten times as long make the penalty ten times cheaper.
    # Afterwards both cost the same.
    x, W_enc, b_enc, W_dec, b_dec = _sae(seed=5)
    cheat = W_enc / 10, b_enc / 10, W_dec * 10
    losses = []
    for weights in (
        (W_enc, b_enc, W_dec),
        cheat,
        unit_decoder(W_enc, b_enc, W_dec),
        unit_decoder(*cheat),
    ):
        losses.append(sae_loss(x, *sae_forward(x, *weights, b_dec), 0.5))
    assert losses[1] < losses[0] and np.isclose(losses[2], losses[3])


def test_the_arguments_stay_as_they_were():
    arrays = _sae(seed=6)
    keep = [a.copy() for a in arrays]
    x_hat, f = sae_forward(*arrays)
    sae_loss(arrays[0], x_hat, f, 0.1)
    unit_decoder(*arrays[1:4])
    assert all(np.array_equal(a, b) for a, b in zip(arrays, keep))
