import numpy as np

from _load import load_solution

_module = load_solution(__file__)
held = _module.held
slim = _module.slim


def test_an_array_with_memory_of_its_own():
    a = np.zeros(100)
    assert held(a) == 800 and slim(a) is a


def test_a_view_holds_the_whole():
    a = np.zeros((100, 10))
    assert held(a[:2]) == 8000 and held(a[::7, 3]) == 8000 and held(a.T) == 8000


def test_a_view_of_a_view_of_a_view():
    a = np.zeros(1000, dtype=np.int32)
    assert held(a[10:][::2][5:7].reshape(2, 1)) == 4000


def test_a_chain_that_numpy_does_not_shorten():
    class Marked(np.ndarray):
        """NumPy keeps such an array as the base of its views,
        also if it is a view itself."""

    whole = np.zeros(1000)
    middle = whole[:500].view(Marked)
    end = middle[:3].view(np.ndarray)[:2]
    assert held(end) == 8000


def test_a_small_piece_gets_memory_of_its_own():
    a = np.arange(1000.0)
    piece = a[5:8]
    got = slim(piece)
    assert (
        got.tolist() == [5, 6, 7] and not np.shares_memory(got, a) and held(got) == 24
    )


def test_a_large_piece_stays_a_view():
    a = np.arange(1000.0)
    for piece in (a[:500], a[1:], a[::2], a.reshape(10, 100)):
        assert slim(piece) is piece
    assert slim(a[:499]).base is None


def test_a_copy_is_free_already():
    a = np.zeros(1000)
    small = a[[1, 2, 3]]
    assert held(small) == 24 and slim(small) is small


def test_memory_that_belongs_to_no_array():
    a = np.frombuffer(bytes(80), dtype=np.uint8)
    assert held(a) == 80 and held(a[:4]) == 80


def test_the_input_is_left_as_it_was():
    a = np.arange(100.0)
    slim(a[:3])[:] = 7
    assert a[0] == 0
