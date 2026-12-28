import numpy as np

from _load import load_solution

make_lm_windows = load_solution(__file__).make_lm_windows


def test_two_windows_by_hand():
    X, Y = make_lm_windows(
        np.array([10, 11, 12, 13, 14, 15, 16]), block_size=3, stride=3
    )
    assert np.array_equal(X, [[10, 11, 12], [13, 14, 15]])
    assert np.array_equal(Y, [[11, 12, 13], [14, 15, 16]])


def test_the_last_target_has_to_exist():
    # Six tokens: the second window would need a seventh.
    X, _ = make_lm_windows(np.arange(6), block_size=3, stride=3)
    assert np.array_equal(X, [[0, 1, 2]])


def test_windows_can_overlap():
    X, Y = make_lm_windows(np.arange(5), block_size=2, stride=1)
    assert np.array_equal(X, [[0, 1], [1, 2], [2, 3]])
    assert np.array_equal(Y, [[1, 2], [2, 3], [3, 4]])


def test_windows_can_leave_something_out():
    X, _ = make_lm_windows(np.arange(20), block_size=2, stride=8)
    assert np.array_equal(X, [[0, 1], [8, 9], [16, 17]])


def test_a_text_that_is_too_short_has_no_windows():
    for n in (0, 1, 4):
        X, Y = make_lm_windows(np.arange(n), block_size=4, stride=2)
        assert X.shape == Y.shape == (0, 4)
    X, Y = make_lm_windows(np.arange(5), block_size=4, stride=2)
    assert np.array_equal(X, [[0, 1, 2, 3]])


def test_every_target_is_the_token_behind_its_input():
    ids = np.random.default_rng(0).integers(0, 1000, size=500)
    for block, stride in ((7, 7), (16, 5), (1, 3)):
        X, Y = make_lm_windows(ids, block, stride)
        for k, s in enumerate(range(0, 500 - block, stride)):
            assert np.array_equal(X[k], ids[s : s + block])
            assert np.array_equal(Y[k], ids[s + 1 : s + block + 1])
        assert len(X) == len(range(0, 500 - block, stride))


def test_the_type_stays_and_the_text_too():
    ids = np.arange(9, dtype=np.uint16)
    X, Y = make_lm_windows(ids, 2, 2)
    assert X.dtype == Y.dtype == np.uint16
    X[:] = 0
    assert np.array_equal(ids, np.arange(9))
