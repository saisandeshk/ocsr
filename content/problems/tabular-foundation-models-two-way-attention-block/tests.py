import numpy as np

from _load import load_solution

mod = load_solution(__file__)
row_wise_attention, column_wise_attention = (
    mod.row_wise_attention,
    mod.column_wise_attention,
)
two_way_attention_block = mod.two_way_attention_block


def some_table(seed, R=4, C=3, d=5):
    rng = np.random.default_rng(seed)
    return (
        rng.normal(size=(R, C, d)),
        tuple(rng.normal(size=(3, d, d))),
        tuple(rng.normal(size=(3, d, d))),
    )


def one_cell(x, others, w):
    # What a single cell x takes from a list of cells.
    scores = np.array([(x @ w[0]) @ (o @ w[1]) for o in others]) / np.sqrt(len(x))
    share = np.exp(scores - scores.max())
    return sum(s * (o @ w[2]) for s, o in zip(share / share.sum(), others))


def test_a_cell_takes_from_its_row():
    table, w, _ = some_table(0)
    got = row_wise_attention(table, *w)
    assert got.shape == table.shape
    for r, c in np.ndindex(4, 3):
        assert np.allclose(got[r, c], one_cell(table[r, c], table[r], w))


def test_a_cell_takes_from_its_column():
    table, w, _ = some_table(1)
    got = column_wise_attention(table, *w)
    assert got.shape == table.shape
    for r, c in np.ndindex(4, 3):
        assert np.allclose(got[r, c], one_cell(table[r, c], table[:, c], w))


def test_the_block_goes_along_the_rows_first_and_adds():
    table, rows, columns = some_table(2)
    middle = table + np.stack([[one_cell(x, row, rows) for x in row] for row in table])
    want = middle.copy()
    for r, c in np.ndindex(4, 3):
        want[r, c] += one_cell(middle[r, c], middle[:, c], columns)
    assert np.allclose(two_way_attention_block(table, rows, columns), want)


def test_weights_of_zero_leave_the_table_as_it_is():
    table, zero = some_table(3)[0], (np.zeros((5, 5)),) * 3
    assert np.array_equal(two_way_attention_block(table, zero, zero), table)


def test_shuffled_rows_and_columns_give_the_shuffled_result():
    table, rows, columns = some_table(4, R=6, C=5)
    p, q = (
        np.random.default_rng(5).permutation(6),
        np.random.default_rng(6).permutation(5),
    )
    got = two_way_attention_block(table[p][:, q], rows, columns)
    assert np.allclose(got, two_way_attention_block(table, rows, columns)[p][:, q])


def test_one_cell_reaches_the_whole_table_in_one_block():
    table, rows, columns = some_table(7)
    rows, columns = [0.3 * w for w in rows], [0.3 * w for w in columns]
    changed = table.copy()
    changed[2, 1] += 1
    difference = two_way_attention_block(
        changed, rows, columns
    ) - two_way_attention_block(table, rows, columns)
    assert np.all(np.abs(difference).max(axis=2) > 1e-9)


def test_the_same_weights_fit_a_table_of_any_size():
    _, rows, columns = some_table(8)
    for R, C in ((1, 1), (1, 7), (20, 2)):
        table = np.random.default_rng(9).normal(size=(R, C, 5))
        before = table.copy()
        assert two_way_attention_block(table, rows, columns).shape == (
            R,
            C,
            5,
        ) and np.array_equal(table, before)
