import random

import pytest
from _load import load_solution

Vector = load_solution(__file__).Vector

TENS = [0, 10, 20, 30, 40, 50, 60, 70]


def test_a_vector_looks_at_the_list():
    numbers = list(TENS)
    v = Vector(numbers)
    assert (
        len(v) == 8
        and v[0] == 0
        and v[3] == 30
        and v.buffer is numbers
        and v.tolist() == TENS
    )


def test_from_an_offset_with_a_stride():
    v = Vector(TENS, 1, 2, 3)
    assert len(v) == 3 and v.tolist() == [10, 30, 50]


def test_places_from_the_end():
    v = Vector(TENS, 1, 2, 3)
    assert v[-1] == 50 and v[-3] == 10


def test_beyond_the_ends():
    v = Vector(TENS, 1, 2, 3)
    for i in (3, -4, 100):
        with pytest.raises(IndexError):
            v[i]
        with pytest.raises(IndexError):
            v[i] = 1


def test_a_slice_looks_at_the_same_list():
    v = Vector(list(TENS))
    w = v[1:7:2]
    assert isinstance(w, Vector) and w.buffer is v.buffer
    assert (w.offset, w.stride, w.length) == (1, 2, 3) and w.tolist() == [10, 30, 50]


def test_writing_into_a_slice_changes_the_whole():
    v = Vector(list(TENS))
    v[2:5][1] = 99
    assert v[3] == 99 and v.tolist() == [0, 10, 20, 99, 40, 50, 60, 70]


def test_a_slice_of_a_slice():
    w = Vector(TENS)[1:8:2][1::2]
    assert w.tolist() == [30, 70] and (w.offset, w.stride) == (3, 4)


def test_a_slice_that_runs_backwards():
    w = Vector(TENS)[1:7:2][::-1]
    assert w.tolist() == [50, 30, 10] and w.stride == -2 and w[-1] == 10


def test_an_empty_slice():
    v = Vector(TENS)
    assert v[5:2].tolist() == [] and len(v[8:]) == 0 and v[5:2][::-1].tolist() == []
    with pytest.raises(IndexError):
        v[5:2][0]


def test_a_list_from_it_is_a_copy():
    v = Vector(list(TENS))
    v.tolist()[0] = 5
    assert v[0] == 0


def test_a_slice_of_ten_million_costs_nothing():
    class Counting(list):
        reads = 0

        def __getitem__(self, i):
            Counting.reads += 1
            return super().__getitem__(i)

    v = Vector(Counting([0]) * 1_000_000)
    v.buffer = Counting(v.buffer)
    assert len(v[::2][::-1]) == 500_000 and Counting.reads == 0


def test_any_chain_of_slices_agrees_with_a_list():
    rng = random.Random(0)

    def end():
        return rng.choice([None, *range(-10, 11)])

    for _ in range(500):
        numbers = list(range(rng.randrange(9)))
        v, plain = Vector(list(numbers)), numbers
        for _ in range(3):
            key = slice(end(), end(), rng.choice([None, 1, 2, 3, -1, -2]))
            v, plain = v[key], plain[key]
            assert v.tolist() == plain and len(v) == len(plain)
