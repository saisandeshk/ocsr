import numpy as np

from _load import load_solution

_module = load_solution(__file__)
make_codes, look_up = _module.make_codes, _module.look_up
network_input, table_gradients = _module.network_input, _module.table_gradients


def some(N=6, F=2, sizes=((4, 3), (5, 1)), seed=0):
    rng = np.random.default_rng(seed)
    codes = np.column_stack([rng.integers(k, size=N) for k, _ in sizes])
    return rng.normal(size=(N, F)), codes, [rng.normal(size=size) for size in sizes]


def test_the_codes_follow_the_first_appearance():
    assert (
        make_codes(["c", "a", "c", "b", "a", "c"]) == {"c": 1, "a": 2, "b": 3}
        and make_codes([]) == {}
    )


def test_rare_names_get_no_code():
    values = ["c", "a", "c", "b", "a", "c"]
    assert (
        make_codes(values, at_least=2) == {"c": 1, "a": 2}
        and make_codes(values, at_least=4) == {}
    )
    assert make_codes(["x", "y", "z", "y", "z"], at_least=2) == {"y": 1, "z": 2}


def test_unknown_names_are_code_zero():
    got = look_up(["b", "never seen", "a", "B"], {"a": 1, "b": 2})
    assert got.tolist() == [2, 0, 1, 0] and np.issubdtype(got.dtype, np.integer)
    assert look_up([], {"a": 1}).shape == (0,)


def test_numbers_and_rows_stand_side_by_side():
    numbers, codes = np.array([[0.5], [0.7]]), np.array([[2, 0], [1, 1]])
    tables = [np.array([[1.0, 2], [3, 4], [5, 6]]), np.array([[-1.0], [-2]])]
    assert np.allclose(
        network_input(numbers, codes, tables), [[0.5, 5, 6, -1], [0.7, 3, 4, -2]]
    )


def test_a_table_may_have_no_numbers_or_no_names():
    numbers, codes, tables = some()
    assert network_input(np.zeros((6, 0)), codes, tables).shape == (6, 4)
    assert np.array_equal(
        network_input(numbers, np.zeros((6, 0), dtype=int), []), numbers
    )
    assert table_gradients(np.ones((6, 2)), np.zeros((6, 0), dtype=int), []) == []


def test_a_name_that_comes_twice_gets_both_gradients():
    tables = [np.zeros((4, 2))]
    grad = np.array([[9.0, 1, 10], [9.0, 2, 20], [9.0, 4, 40]])
    (got,) = table_gradients(grad, np.array([[2], [0], [2]]), tables)
    assert np.allclose(got, [[2, 20], [0, 0], [5, 50], [0, 0]])


def test_the_gradients_agree_with_small_differences():
    numbers, codes, tables = some(N=9, seed=1)
    c = np.random.default_rng(2).normal(size=(9, 6))
    loss = lambda tables: (np.sin(network_input(numbers, codes, tables)) * c).sum()
    grads = table_gradients(
        np.cos(network_input(numbers, codes, tables)) * c, codes, tables
    )
    for k, table in enumerate(tables):
        assert grads[k].shape == table.shape
        for index in np.ndindex(table.shape):
            up, down = ([t.copy() for t in tables] for _ in range(2))
            up[k][index] += 1e-6
            down[k][index] -= 1e-6
            assert np.isclose(
                grads[k][index], (loss(up) - loss(down)) / 2e-6, atol=1e-7
            )


def test_the_row_for_the_unknown_is_trained_by_rare_names():
    values = ["often"] * 5 + ["once", "also once"]
    for at_least, trained in ((1, False), (2, True)):
        codes = look_up(values, make_codes(values, at_least))[:, None]
        (grad,) = table_gradients(np.ones((7, 2)), codes, [np.zeros((4, 2))])
        assert grad[0].any() == trained


def test_what_is_passed_in_stays():
    numbers, codes, tables = some(seed=3)
    before = [a.copy() for a in (numbers, codes, *tables)]
    table_gradients(network_input(numbers, codes, tables), codes, tables)
    assert all(np.array_equal(a, b) for a, b in zip(before, (numbers, codes, *tables)))
