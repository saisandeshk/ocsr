import numpy as np

from _load import load_solution

_module = load_solution(__file__)
bert_batch, bert_input_embedding = _module.bert_batch, _module.bert_input_embedding

MARKS = dict(cls=101, sep=102, pad=0)


def row(a, b, max_len=512):
    tokens, segments, mask = bert_batch([(a, b)], max_len, **MARKS)
    assert mask.tolist() == [[1] * tokens.shape[1]]
    return tokens[0].tolist(), segments[0].tolist()


def test_a_pair_has_three_marks():
    assert row([5, 6], [7]) == ([101, 5, 6, 102, 7, 102], [0, 0, 0, 0, 1, 1])


def test_a_single_text_has_two():
    assert row([5, 6, 7], None) == ([101, 5, 6, 7, 102], [0] * 5)
    assert row([5, 6, 7, 8], None, max_len=4) == ([101, 5, 6, 102], [0] * 4)


def test_the_filler_is_marked_and_as_short_as_possible():
    tokens, segments, mask = bert_batch(
        [([1], [2]), ([3, 4, 5], [6, 7]), ([8], None)], 100, 101, 102, -9
    )
    assert tokens.tolist() == [
        [101, 1, 102, 2, 102, -9, -9, -9],
        [101, 3, 4, 5, 102, 6, 7, 102],
        [101, 8, 102, -9, -9, -9, -9, -9],
    ]
    assert segments.tolist() == [
        [0, 0, 0, 1, 1, 0, 0, 0],
        [0, 0, 0, 0, 0, 1, 1, 1],
        [0] * 8,
    ]
    assert mask.tolist() == [[1] * 5 + [0] * 3, [1] * 8, [1] * 3 + [0] * 5]
    assert all(np.issubdtype(x.dtype, np.integer) for x in (tokens, segments, mask))


def test_the_longer_text_is_shortened_first():
    a, b = list(range(10, 30)), [50, 51, 52]
    assert row(a, b, max_len=12)[0] == [101, *a[:6], 102, *b, 102]
    assert row(b, a, max_len=12)[0] == [101, *b, 102, *a[:6], 102]


def test_of_equal_texts_the_second_loses_first():
    a, b = [10, 11, 12, 13], [20, 21, 22, 23]
    assert row(a, b, max_len=10)[0] == [101, 10, 11, 12, 13, 102, 20, 21, 22, 102]
    assert row(a, b, max_len=9)[0] == [101, 10, 11, 12, 102, 20, 21, 22, 102]
    assert row(a, b, max_len=5)[0] == [101, 10, 102, 20, 102]


def test_the_three_vectors_are_added():
    rng = np.random.default_rng(0)
    tok, seg, pos = (
        rng.normal(size=(9, 4)),
        rng.normal(size=(2, 4)),
        rng.normal(size=(7, 4)),
    )
    ids, parts = np.array([[8, 3, 3], [0, 1, 2]]), np.array([[0, 0, 1], [1, 1, 0]])
    got = bert_input_embedding(ids, parts, tok, seg, pos)
    assert got.shape == (2, 3, 4)
    for n in range(2):
        for t in range(3):
            assert np.allclose(got[n, t], tok[ids[n, t]] + seg[parts[n, t]] + pos[t])
    assert np.allclose(bert_input_embedding(ids[0], parts[0], tok, seg, pos), got[0])


def test_the_lists_and_tables_stay_as_they_are():
    a, b, tables = (
        [1, 2, 3, 4, 5],
        [6, 7, 8, 9],
        (np.ones((5, 2)), np.ones((2, 2)), np.ones((5, 2))),
    )
    bert_batch([(a, b)], 6, **MARKS)
    bert_input_embedding(np.array([0, 1]), np.array([0, 1]), *tables)
    assert (
        a == [1, 2, 3, 4, 5]
        and b == [6, 7, 8, 9]
        and all((t == 1).all() for t in tables)
    )
