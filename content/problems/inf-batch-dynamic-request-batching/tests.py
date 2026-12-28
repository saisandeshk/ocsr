import math
import random

from _load import load_solution

mod = load_solution(__file__)
make_batches, padding_share = mod.make_batches, mod.padding_share


def test_texts_of_one_length_fill_the_table():
    assert make_batches([5] * 7, most=15) == [[0, 1, 2], [3, 4, 5], [6]]


def test_short_texts_come_first():
    assert make_batches([9, 2, 7, 1], most=100) == [[3, 1, 2, 0]]


def test_the_longest_row_counts_for_all():
    # Rows 1, 1, 1 make 3 places; with the 4 it would be 16.
    assert make_batches([1, 1, 1, 4], most=15) == [[0, 1, 2], [3]]
    assert make_batches([1, 1, 1, 4], most=16) == [[0, 1, 2, 3]]


def test_a_text_that_is_too_long_goes_alone():
    assert make_batches([50, 3, 60, 3], most=10) == [[1, 3], [0], [2]]


def test_every_text_is_in_exactly_one_batch():
    rng = random.Random(0)
    lengths = [rng.randint(1, 400) for _ in range(500)]
    batches = make_batches(lengths, most=2000)
    assert sorted(i for batch in batches for i in batch) == list(range(500))
    for batch in batches:
        assert len(batch) == 1 or len(batch) * max(lengths[i] for i in batch) <= 2000


def test_no_batch_could_take_the_next_text():
    rng = random.Random(1)
    lengths = [rng.randint(1, 100) for _ in range(300)]
    batches = make_batches(lengths, most=700)
    for batch, after in zip(batches, batches[1:]):
        assert (len(batch) + 1) * lengths[after[0]] > 700


def test_the_share_of_the_padding():
    # Tables of 2 x 5 and 1 x 3 places, with 5 + 1 + 3 words.
    assert math.isclose(padding_share([5, 1, 3], [[0, 1], [2]]), 4 / 13)
    assert padding_share([4, 4], [[0, 1]]) == 0


def test_sorting_saves_most_of_the_padding():
    rng = random.Random(2)
    lengths = [int(rng.lognormvariate(4, 1)) + 1 for _ in range(2000)]
    mixed = [list(range(i, min(i + 16, 2000))) for i in range(0, 2000, 16)]
    assert (
        padding_share(lengths, mixed) > 0.6
        and padding_share(lengths, make_batches(lengths, 4096)) < 0.05
    )


def test_no_texts_need_no_batches():
    assert make_batches([], most=10) == [] and padding_share([], []) == 0
