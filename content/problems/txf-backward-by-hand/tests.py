import numpy as np

from _load import load_solution

mod = load_solution(__file__)
norm, attention, loss, start = mod.norm, mod.attention, mod.loss, mod.start
norm_backward, attention_backward = mod.norm_backward, mod.attention_backward
gradients = mod.gradients

SHAPES = {
    "embed": (7, 4), "place": (9, 4), "query": (4, 3), "key": (4, 3),
    "value": (4, 5), "out": (5, 4), "up": (4, 6), "down": (6, 4),
}  # fmt: skip
TOKENS = np.array([3, 1, 3, 3, 0, 6, 1])


def small(seed=0):
    rng = np.random.default_rng(seed)
    return {name: rng.normal(size=shape) for name, shape in SHAPES.items()}


def slope(f, x, eps=1e-6):
    """The gradient of a function that returns a number, by changing each entry."""
    x = x.copy()
    result = np.zeros_like(x)
    for i in np.ndindex(x.shape):
        kept = x[i]
        x[i] = kept + eps
        above = f(x)
        x[i] = kept - eps
        result[i] = (above - f(x)) / (2 * eps)
        x[i] = kept
    return result


def close(a, b):
    assert a.shape == b.shape
    np.testing.assert_allclose(a, b, rtol=1e-6, atol=1e-8)


def test_back_through_the_norm_of_one_row():
    got = norm_backward(np.array([[1.0, 0.0]]), np.array([[3.0, 4.0]]))
    r = np.sqrt(12.5)
    close(got, np.array([[1 / r - 9 / 25 / r, -12 / 25 / r]]))


def test_back_through_the_norm_of_many_rows():
    rng = np.random.default_rng(1)
    G, X = rng.normal(size=(5, 3)), rng.normal(size=(5, 3)) * 4
    got = norm_backward(G, X)
    close(got, slope(lambda X: (norm(X) * G).sum(), X))
    np.testing.assert_allclose((got * X).sum(axis=1), 0, atol=1e-12)


def test_attention_gives_the_right_gradient_to_its_input():
    p, rng = small(), np.random.default_rng(2)
    G, A = rng.normal(size=(6, 4)), rng.normal(size=(6, 4))
    close(
        attention_backward(G, A, p)[0], slope(lambda A: (attention(A, p) * G).sum(), A)
    )


def test_attention_gives_the_right_gradients_to_its_matrices():
    p, rng = small(), np.random.default_rng(3)
    G, A = rng.normal(size=(6, 4)), rng.normal(size=(6, 4))
    got = attention_backward(G, A, p)[1]
    assert set(got) == {"query", "key", "value", "out"}
    for name in got:
        close(
            got[name], slope(lambda W: (attention(A, p | {name: W}) * G).sum(), p[name])
        )


def test_a_letter_does_not_blame_those_that_come_later():
    p, rng = small(), np.random.default_rng(4)
    G, A = np.zeros((6, 4)), rng.normal(size=(6, 4))
    G[2] = 1
    dA, _ = attention_backward(G, A, p)
    assert (dA[3:] == 0).all() and (dA[:3] != 0).all()


def test_gradients_return_the_loss_and_all_shapes():
    p = small()
    value, got = gradients(p, TOKENS)
    assert type(value) is float and abs(value - loss(p, TOKENS)) < 1e-12
    assert {name: g.shape for name, g in got.items()} == SHAPES


def test_every_parameter_has_the_right_gradient():
    for seed in range(3):
        p = small(seed)
        _, got = gradients(p, TOKENS)
        for name in p:
            close(got[name], slope(lambda W: loss(p | {name: W}, TOKENS), p[name]))


def test_places_after_the_text_get_no_gradient():
    _, got = gradients(small(), TOKENS)
    assert (got["place"][6:] == 0).all() and (got["place"][:6] != 0).any(axis=1).all()


def test_nothing_that_is_passed_in_is_changed():
    p, tokens = small(), TOKENS.copy()
    gradients(p, tokens)
    assert all((p[name] == small()[name]).all() for name in p)
    assert (tokens == TOKENS).all()


def test_the_model_learns_a_line_by_heart():
    text = "she sells sea shells"
    letters = sorted(set(text))
    tokens = np.array([letters.index(c) for c in text])
    p = start(len(letters), len(text), np.random.default_rng(5))
    before = loss(p, tokens)
    for _ in range(150):
        _, got = gradients(p, tokens)
        p = {name: p[name] - 0.3 * got[name] for name in p}
    assert before > 1.5 and loss(p, tokens) < 0.1
