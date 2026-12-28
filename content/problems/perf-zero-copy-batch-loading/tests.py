import tempfile
import tracemalloc
from pathlib import Path

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
batch, random_starts = mod.batch, mod.random_starts


def book(tokens, name="book.bin"):
    path = Path(tempfile.mkdtemp()) / name
    np.asarray(tokens, dtype=np.uint16).tofile(path)
    return path


def test_the_answers_are_one_token_later():
    x, y = batch(book([5, 9, 2, 8, 4, 7]), np.array([1, 0]), 3)
    assert x.tolist() == [[9, 2, 8], [5, 9, 2]] and y.tolist() == [[2, 8, 4], [9, 2, 8]]


def test_the_last_piece_of_the_file_can_be_read():
    x, y = batch(book(range(10)), np.array([6]), 3)
    assert x.tolist() == [[6, 7, 8]] and y.tolist() == [[7, 8, 9]]


def test_large_token_numbers_stay_positive():
    x, _ = batch(book([65_535, 40_000, 1]), np.array([0]), 2)
    assert x.dtype == np.int64 and x.tolist() == [[65_535, 40_000]]


def test_every_allowed_place_is_drawn_and_no_other():
    starts = random_starts(book(range(12)), 2000, 4, np.random.default_rng(0))
    assert starts.shape == (2000,) and sorted(set(starts.tolist())) == list(range(8))


def test_all_places_are_equally_likely():
    starts = random_starts(str(book(range(9))), 40_000, 5, np.random.default_rng(1))
    np.testing.assert_allclose(np.bincount(starts) / 40_000, 0.25, atol=0.02)


def test_the_generator_is_asked_once():
    path = book(range(50))
    got = random_starts(path, 6, 10, np.random.default_rng(3))
    assert got.tolist() == np.random.default_rng(3).integers(0, 40, size=6).tolist()


def test_the_file_never_comes_into_the_memory():
    path = Path(tempfile.mkdtemp()) / "large.bin"
    with open(path, "wb") as f:
        f.truncate(100_000_000)
    try:
        rng = np.random.default_rng(0)
        tracemalloc.start()
        for _ in range(5):
            x, y = batch(path, random_starts(path, 32, 1024, rng), 1024)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        assert x.shape == y.shape == (32, 1024) and peak < 5e6
    finally:
        path.unlink()
