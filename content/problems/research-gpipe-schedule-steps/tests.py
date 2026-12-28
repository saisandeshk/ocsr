import numpy as np

from _load import load_solution

_module = load_solution(__file__)
timeline = _module.timeline
kept = _module.kept


def test_one_stage_has_no_gaps():
    assert timeline(1, 3).tolist() == [[1, 2, 3, -1, -2, -3]]
    assert kept(timeline(1, 3)).tolist() == [[1, 2, 3, 3, 2, 1]]


def test_one_micro_batch_goes_there_and_back():
    assert timeline(3, 1).tolist() == [
        [1, 0, 0, 0, 0, -1],
        [0, 1, 0, 0, -1, 0],
        [0, 0, 1, -1, 0, 0],
    ]


def test_two_stages_and_three_micro_batches():
    assert timeline(2, 3).tolist() == [
        [1, 2, 3, 0, 0, -1, -2, -3],
        [0, 1, 2, 3, -1, -2, -3, 0],
    ]


def test_the_picture_has_as_many_columns_as_units():
    for p in range(1, 7):
        for m in range(1, 9):
            table = timeline(p, m)
            assert table.shape == (p, 2 * (m + p - 1)) and np.issubdtype(
                table.dtype, np.integer
            )
            assert (table[:, -1] != 0).any() and (table != 0).sum() == 2 * p * m


def test_every_pass_follows_the_one_it_waits_for():
    p, m = 5, 7
    table = timeline(p, m)
    when = {(s, v): t for (s, t), v in np.ndenumerate(table) if v}
    for b in range(1, m + 1):
        assert [when[s, b] for s in range(p)] == list(range(when[0, b], when[0, b] + p))
        assert [when[s, -b] for s in reversed(range(p))] == list(
            range(when[p - 1, -b], when[p - 1, -b] + p)
        )
    assert when[p - 1, -1] == when[p - 1, m] + 1


def test_the_share_of_the_gaps():
    table = timeline(4, 12)
    assert np.isclose((table == 0).mean(), 3 / 15)


def test_every_stage_keeps_the_whole_batch_at_some_point():
    assert kept(timeline(4, 6)).max(axis=1).tolist() == [6, 6, 6, 6]


def test_another_order_keeps_less():
    # One forward and one backward in turn, as the last stage of another
    # schedule does it.
    table = np.array([[1, -1, 2, -2, 3, -3], [1, 2, -1, 0, -2, 0]])
    before = table.copy()
    assert kept(table).tolist() == [[1, 1, 1, 1, 1, 1], [1, 2, 2, 1, 1, 0]]
    assert np.array_equal(table, before)
