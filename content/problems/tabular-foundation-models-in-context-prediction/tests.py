import numpy as np

from _load import load_solution

mod = load_solution(__file__)
build_table, matching_weights = mod.build_table, mod.matching_weights
in_context_predict = mod.in_context_predict


def some_rows(seed, n=30, m=7, F=3):
    rng = np.random.default_rng(seed)
    return (
        rng.uniform(-2, 2, size=(n, F)),
        rng.normal(size=n),
        rng.uniform(-2, 2, size=(m, F)),
    )


def test_the_table_cell_by_cell():
    table = build_table(
        np.array([[2.0, -3.0]]), np.array([9.0]), np.array([[0.5, 4.0]])
    )
    want = np.zeros((2, 3, 5))
    want[0, 0, [0, 2]], want[0, 1, [1, 2]], want[0, 2, 3] = [2, 4], [-3, 9], 9
    want[1, 0, [0, 2]], want[1, 1, [1, 2]], want[1, 2, 4] = [0.5, 0.25], [4, 16], 1
    assert np.array_equal(table, want)


def test_the_weights_have_few_entries():
    w_query, w_key, w_value = matching_weights(2, 3.0)
    s = 3 * np.sqrt(5)
    want = np.zeros((3, 5, 5))
    want[0, [0, 1, 4], [0, 1, 2]] = s
    want[1, [0, 1, 2, 4], [0, 1, 2, 2]] = [1, 1, -0.5, -1000]
    want[2, 3, 3] = 1
    assert np.allclose([w_query, w_key, w_value], want)


def test_it_is_a_mean_weighted_by_nearness():
    for seed, sharpness in ((0, 1.0), (1, 8.0)):
        train_x, train_y, new_x = some_rows(seed)
        near = np.exp(
            -sharpness / 2 * ((new_x[:, None] - train_x[None]) ** 2).sum(axis=2)
        )
        got = in_context_predict(train_x, train_y, new_x, sharpness)
        assert got.shape == (7,) and np.allclose(got, near @ train_y / near.sum(axis=1))


def test_from_the_mean_of_all_to_the_nearest_row():
    train_x, train_y, new_x = some_rows(2)
    near = ((new_x[:, None] - train_x[None]) ** 2).sum(axis=2).argmin(axis=1)
    assert np.allclose(
        in_context_predict(train_x, train_y, new_x, 5000.0), train_y[near], atol=1e-3
    )
    assert np.allclose(
        in_context_predict(train_x / 10, train_y, new_x / 10, 0.1),
        train_y.mean(),
        atol=0.02,
    )


def test_a_new_row_that_is_known_gets_its_target():
    x = np.array([[0.0, 0], [1, 0], [0, 1], [1, 1]])
    y = np.array([5.0, -1, 2, 0])
    assert np.allclose(in_context_predict(x, y, x[::-1], 60.0), y[::-1], atol=1e-6)


def test_new_rows_do_not_influence_each_other():
    train_x, train_y, new_x = some_rows(3)
    together = in_context_predict(train_x, train_y, new_x, 5.0)
    alone = [in_context_predict(train_x, train_y, row[None], 5.0)[0] for row in new_x]
    assert np.allclose(together, alone)


def test_the_order_of_the_known_rows_does_not_count():
    train_x, train_y, new_x = some_rows(4)
    p = np.random.default_rng(5).permutation(30)
    a, b = (
        in_context_predict(train_x[i], train_y[i], new_x, 5.0)
        for i in (np.arange(30), p)
    )
    assert np.allclose(a, b)


def test_another_table_gives_other_answers_at_once():
    x = np.random.default_rng(6).uniform(-2, 2, size=(800, 2))
    new = np.array([[0.5, -1.0], [-1.0, 1.0]])
    for rule in (lambda x: x[:, 0] - 2 * x[:, 1], lambda x: np.sin(2 * x[:, 0])):
        assert np.allclose(
            in_context_predict(x, rule(x), new, 60.0), rule(new), atol=0.12
        )
