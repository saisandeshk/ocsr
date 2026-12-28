import numpy as np

from _load import load_solution

_module = load_solution(__file__)
share_after = _module.share_after
lead_after = _module.lead_after


def test_one_game_by_hand():
    throws = np.array([[False, True, True, True]])
    assert np.allclose(share_after(throws), [[0, 1 / 2, 2 / 3, 3 / 4]])
    assert lead_after(throws).tolist() == [[-1, 0, 1, 2]]


def test_every_game_is_counted_on_its_own():
    throws = np.array([[True, True, True], [False, False, False]])
    assert np.allclose(share_after(throws), [[1, 1, 1], [0, 0, 0]])
    assert lead_after(throws).tolist() == [[1, 2, 3], [-1, -2, -3]]


def test_as_many_games_as_throws():
    throws = np.array([[True, False], [True, True]])
    assert np.allclose(share_after(throws), [[1, 0.5], [1, 1]]) and lead_after(
        throws
    ).tolist() == [[1, 0], [1, 2]]


def test_agrees_with_counting_from_the_start_each_time():
    throws = np.random.default_rng(0).random((4, 30)) < 0.3
    share, lead = share_after(throws), lead_after(throws)
    assert share.shape == lead.shape == (4, 30)
    for g in range(4):
        for n in range(1, 31):
            heads = sum(bool(t) for t in throws[g, :n])
            assert np.isclose(share[g, n - 1], heads / n) and lead[
                g, n - 1
            ] == heads - (n - heads), (g, n)


def test_the_lead_is_a_whole_number_that_can_be_negative():
    lead = lead_after(np.zeros((2, 5), bool))
    assert np.issubdtype(lead.dtype, np.signedinteger) and lead.min() == -5


def test_the_share_settles_and_the_lead_grows():
    throws = np.random.default_rng(1).random((300, 6400)) < 0.5
    off = np.abs(share_after(throws) - 0.5).mean(axis=0)
    lead = np.abs(lead_after(throws)).mean(axis=0)
    assert 6 < off[99] / off[6399] < 10 and 6 < lead[6399] / lead[99] < 10


def test_the_throws_stay_as_they_were():
    throws = np.array([[True, False, True]])
    share_after(throws)
    lead_after(throws)
    assert throws.tolist() == [[True, False, True]]
