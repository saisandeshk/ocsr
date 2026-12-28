import numpy as np

from _load import load_solution

mod = load_solution(__file__)
block, set_block, risk = mod.block, mod.set_block, mod.risk


def grid():
    return np.arange(30).reshape(5, 6)


def test_two_rows_and_two_columns():
    assert block(grid(), [0, 2], [1, 3]).tolist() == [[1, 3], [13, 15]]


def test_lists_of_different_lengths_in_any_order():
    got = block(grid(), [4, 0, 1], [5, 2])
    assert got.tolist() == [[29, 26], [5, 2], [11, 8]] and block(
        grid(), [3], [0, 1, 2]
    ).shape == (1, 3)


def test_rows_twice_and_numbers_from_the_end():
    assert block(grid(), [1, 1, -1], [-1]).tolist() == [[11], [11], [29]]


def test_the_block_is_a_copy():
    table = grid()
    block(table, [0, 1], [0, 1])[:] = -5
    assert np.array_equal(table, grid())


def test_writing_a_number_reaches_the_table():
    table = grid()
    assert set_block(table, [0, 3], [1, 4, 5], -1) is None
    want = [
        [-1 if r in (0, 3) and c in (1, 4, 5) else 6 * r + c for c in range(6)]
        for r in range(5)
    ]
    assert table.tolist() == want


def test_writing_a_block_of_values():
    table = grid()
    set_block(table, [2, 0], [3, 1, 0], np.array([[1, 2, 3], [4, 5, 6]]))
    assert table[2, [3, 1, 0]].tolist() == [1, 2, 3] and table[
        0, [3, 1, 0]
    ].tolist() == [4, 5, 6]
    assert table[1].tolist() == grid()[1].tolist()


def test_the_risk_of_one_share_is_its_own_spread():
    assert np.isclose(risk(np.diag([4.0, 9.0, 16.0]), [1], np.array([1.0])), 3)


def test_the_risk_counts_what_two_shares_have_in_common():
    c = np.array([[4.0, 1.0, 3.8], [1.0, 9.0, 0.0], [3.8, 0.0, 4.0]])
    # 0.25 * (4 + 4 + 2 * 3.8) = 3.9
    got = risk(c, [0, 2], np.array([0.5, 0.5]))
    assert np.isclose(got, np.sqrt(3.9)) and type(got) is float


def test_the_risk_agrees_with_the_spread_of_real_returns():
    rng = np.random.default_rng(0)
    returns = rng.normal(size=(400, 7)) @ rng.normal(size=(7, 7))
    c, chosen, w = (
        np.cov(returns, rowvar=False),
        [5, 1, 6, 2],
        np.array([0.1, 0.4, 0.3, 0.2]),
    )
    before = c.copy()
    assert np.isclose(
        risk(c, chosen, w), np.std(returns[:, chosen] @ w, ddof=1)
    ) and np.array_equal(c, before)
