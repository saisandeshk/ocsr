import numpy as np

from _load import load_solution

_module = load_solution(__file__)
Stage = _module.Stage
train_step = _module.train_step


def some(N, widths, seed=0):
    rng = np.random.default_rng(seed)
    Ws = [rng.normal(size=pair) for pair in zip(widths, widths[1:])]
    return Ws, rng.normal(size=(N, widths[0])), rng.normal(size=(N, widths[-1]))


def loss_of(Ws, X, Y):
    for W in Ws:
        X = np.tanh(X @ W)
    return np.sum((X - Y) ** 2) / len(X)


def by_differences(Ws, X, Y, h=1e-6):
    grads = []
    for k, W in enumerate(Ws):
        g = np.zeros_like(W)
        for at in np.ndindex(W.shape):
            up, down = [V.copy() for V in Ws], [V.copy() for V in Ws]
            up[k][at] += h
            down[k][at] -= h
            g[at] = (loss_of(up, X, Y) - loss_of(down, X, Y)) / (2 * h)
        grads.append(g)
    return grads


def test_one_stage_by_hand():
    stage = Stage(np.array([[0.0], [0.0]]))
    assert np.allclose(
        stage.forward(0, np.array([[1.0, 2.0], [3.0, 4.0]])), [[0.0], [0.0]]
    )
    assert stage.backward(0, np.array([[1.0], [10.0]])).shape == (2, 2)
    assert np.allclose(stage.grad, [[31.0], [42.0]])


def test_what_goes_back_is_the_gradient_for_the_input():
    stage = Stage(np.array([[1.0, -2.0]]))
    y = stage.forward(0, np.array([[0.3]]))
    got = stage.backward(0, np.array([[5.0, 7.0]]))
    assert np.allclose(got, 5 * (1 - y[0, 0] ** 2) * 1 + 7 * (1 - y[0, 1] ** 2) * -2)


def test_the_gradients_of_three_stages_agree_with_differences():
    Ws, X, Y = some(4, (3, 5, 4, 2))
    stages = [Stage(W) for W in Ws]
    assert np.isclose(train_step(stages, X, Y, 2), loss_of(Ws, X, Y))
    for stage, want in zip(stages, by_differences(Ws, X, Y)):
        assert np.allclose(stage.grad, want, atol=1e-6)


def test_any_number_of_pieces_gives_the_same():
    Ws, X, Y = some(7, (3, 4, 2), seed=1)
    want = by_differences(Ws, X, Y)
    for micro in (1, 2, 3, 7):
        stages = [Stage(W) for W in Ws]
        assert np.isclose(train_step(stages, X, Y, micro), loss_of(Ws, X, Y))
        assert all(np.allclose(s.grad, g, atol=1e-6) for s, g in zip(stages, want))


def test_the_pieces_can_come_back_in_any_order():
    W = np.random.default_rng(2).normal(size=(3, 2))
    xs, ds = (
        np.random.default_rng(3).normal(size=(3, 4, 3)),
        np.random.default_rng(4).normal(size=(3, 4, 2)),
    )
    stage, one = Stage(W), Stage(W)
    for i in (0, 1, 2):
        stage.forward(i, xs[i])
    assert set(stage.kept) == {0, 1, 2}
    back = {i: stage.backward(i, ds[i]) for i in (1, 2, 0)}
    for i in range(3):
        one.forward(0, xs[i])
        assert np.allclose(one.backward(0, ds[i]), back[i])
    assert np.allclose(stage.grad, one.grad) and not stage.kept


def test_nothing_is_kept_after_the_step():
    Ws, X, Y = some(5, (2, 3, 2), seed=5)
    stages = [Stage(W) for W in Ws]
    loss = train_step(stages, X, Y, 4)
    assert type(loss) is float and all(len(s.kept) == 0 for s in stages)


def test_a_second_step_adds_its_gradients():
    Ws, X, Y = some(4, (2, 3, 1), seed=6)
    once, twice = [Stage(W) for W in Ws], [Stage(W) for W in Ws]
    train_step(once, X, Y, 2)
    train_step(twice, X, Y, 2)
    train_step(twice, X, Y, 1)
    assert all(np.allclose(b.grad, 2 * a.grad) for a, b in zip(once, twice))


def test_nothing_that_was_passed_in_is_changed():
    Ws, X, Y = some(4, (2, 3, 2), seed=7)
    before = [a.copy() for a in (*Ws, X, Y)]
    train_step([Stage(W) for W in Ws], X, Y, 2)
    assert all(np.array_equal(a, b) for a, b in zip((*Ws, X, Y), before))
