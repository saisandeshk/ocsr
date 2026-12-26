import importlib.util
import os
import tracemalloc

import numpy as np
import pytest

ROOM = 512 * 1024


@pytest.fixture(scope="module")
def flash():
    """The reader's kernel. The GPU is one of the tests' own, with the same load and store."""
    spec = importlib.util.spec_from_file_location("flash", os.environ["SOURCE"])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.flash


class Large:
    def __init__(self, numbers):
        self._numbers = np.array(numbers, np.float32)
        self.shape = self._numbers.shape

    def __getattr__(self, name):
        raise AttributeError(f"a program sees only the shape of a matrix in the large memory, and not its {name}")


class Program:
    def __init__(self, number, names):
        self.number, self.names = number, names
        self.loads, self.stores = [], []

    def load(self, matrix, first, rows):
        there = matrix._numbers[first : first + rows]
        tile = np.zeros((rows, matrix.shape[1]), np.float32)
        tile[: len(there)] = there
        self.loads.append((self.names[id(matrix)], first, len(there)))
        return tile

    def store(self, matrix, first, tile):
        there = matrix._numbers[first : first + len(tile)]
        there[:] = tile[: len(there)]
        self.stores.append((self.names[id(matrix)], first, len(there)))


def launch(kernel, q, k, v, tile, causal=False, only=None):
    """Runs the programs of a grid, the last one first. Gives back what they stored, and the programs."""
    large = [Large(x) for x in (q, k, v, np.full((len(q), v.shape[1]), np.nan))]
    names = {id(x): name for x, name in zip(large, ("q", "k", "v", "out"))}
    programs = [Program(i, names) for i in range(-(-len(q) // tile))]
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        for program in reversed(programs) if only is None else [programs[only]]:
            kernel(program, *large, tile, causal)
    return large[3]._numbers, programs


def exact(q, k, v, causal=False):
    """Attention with its whole matrix, in numbers of eight bytes."""
    q, k, v = (np.array(x, np.float32).astype(np.float64) for x in (q, k, v))
    scores = q @ k.T / np.sqrt(k.shape[1])
    if causal:
        scores[np.triu_indices(len(q), 1, len(k))] = -np.inf
    scores = np.exp(scores - scores.max(axis=1, keepdims=True))
    return scores / scores.sum(axis=1, keepdims=True) @ v


def some(words, size=16, queries=None, seed=0):
    draw = np.random.default_rng(seed)
    return draw.normal(size=(queries or words, size)), draw.normal(size=(words, size)), draw.normal(size=(words, size))


def same(got, want):
    empty = np.flatnonzero(np.isnan(got).any(axis=1))
    assert not len(empty), f"the answer for word {empty[0]} is missing, or it is not a number"
    off = np.abs(got - want).max(axis=1)
    worst = int(off.argmax())
    assert off[worst] < 1e-4, f"the answer for word {worst} is off by {off[worst]:.2g}"


def test_one_tile_is_the_whole_matrix(flash):
    q, k, v = some(8)
    same(launch(flash, q, k, v, 8)[0], exact(q, k, v))


def test_many_tiles_give_the_same_answer_as_the_whole_matrix(flash):
    q, k, v = some(64)
    same(launch(flash, q, k, v, 8)[0], exact(q, k, v))


def test_scores_that_grow_from_tile_to_tile(flash):
    q, k, v = some(32)
    k = q.mean(axis=0) * np.linspace(-3, 3, 32)[:, None] + k * 0.1
    q = np.repeat(q.mean(axis=0, keepdims=True) * 4, 32, axis=0)
    same(launch(flash, q, k, v, 4)[0], exact(q, k, v))


def test_a_length_that_is_no_multiple_of_the_tile(flash):
    for words in 9, 13, 15:
        q, k, v = some(words, seed=words)
        same(launch(flash, q, k, v, 8)[0], exact(q, k, v))


def test_a_word_looks_only_at_itself_and_at_those_before_it(flash):
    q, k, v = some(64)
    same(launch(flash, q, k, v, 8, causal=True)[0], exact(q, k, v, causal=True))


def test_causal_with_a_length_that_is_no_multiple_of_the_tile(flash):
    for words in 1, 7, 13, 29:
        q, k, v = some(words, seed=words)
        same(launch(flash, q, k, v, 8, causal=True)[0], exact(q, k, v, causal=True))


def test_more_words_to_look_at_than_queries(flash):
    q, k, v = some(50, queries=11)
    same(launch(flash, q, k, v, 8)[0], exact(q, k, v))


def test_very_large_scores(flash):
    q, k, v = some(40)
    same(launch(flash, q * 60, k * 60, v, 8)[0], exact(q * 60, k * 60, v))


def test_scores_far_below_zero(flash):
    q, k, v = some(40)
    q, k = np.abs(q) * 60, -np.abs(k) * 60
    same(launch(flash, q, k, v, 8)[0], exact(q, k, v))


def test_a_program_needs_no_other(flash):
    q, k, v = some(40)
    got, _ = launch(flash, q, k, v, 8, causal=True, only=2)
    same(got[16:24], exact(q, k, v, causal=True)[16:24])
    assert np.isnan(np.delete(got, range(16, 24), axis=0)).all(), "program 2 has stored rows of other programs"


def test_the_queries_are_loaded_once_and_the_answer_is_stored_once(flash):
    q, k, v = some(40)
    for program in launch(flash, q, k, v, 8)[1]:
        assert [x for x in program.loads if x[0] == "q"] == [("q", program.number * 8, 8)]
        assert program.stores == [("out", program.number * 8, 8)]


def test_every_key_is_loaded_once_by_each_program(flash):
    q, k, v = some(40)
    for program in launch(flash, q, k, v, 8)[1]:
        for name in "k", "v":
            rows = sum(n for what, _, n in program.loads if what == name)
            assert rows == 40, f"program {program.number} has loaded {rows} rows of {name}"


def test_a_causal_program_never_loads_what_comes_later(flash):
    q, k, v = some(40)
    for program in launch(flash, q, k, v, 8, causal=True)[1]:
        for name in "k", "v":
            rows = sum(n for what, _, n in program.loads if what == name)
            needed = (program.number + 1) * 8
            assert rows == needed, f"program {program.number} needs {needed} rows of {name}, and has loaded {rows}"


def test_a_program_has_room_for_what_it_holds(flash):
    q, k, v = some(4096, size=64, queries=64)
    large = [Large(x) for x in (q, k, v, np.zeros((64, 64)))]
    program = Program(0, {id(x): name for x, name in zip(large, ("q", "k", "v", "out"))})
    tracemalloc.start()
    try:
        flash(program, *large, 64, False)
        held = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert held <= ROOM, f"with 4096 words a program held {held // 1024} KiB, and has room for {ROOM // 1024}"
