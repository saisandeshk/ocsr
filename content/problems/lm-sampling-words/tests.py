import numpy as np

from _load import load_solution

sample_word = load_solution(__file__).sample_word

ITOS = [".", "a", "b"]


class Dice:
    """Gives the numbers that it was told, and counts them."""

    def __init__(self, *numbers):
        self.numbers, self.used = list(numbers), 0

    def random(self):
        self.used += 1
        return self.numbers[self.used - 1]


def test_what_is_certain_needs_no_luck():
    probs = np.array([[0.0, 1.0, 0.0], [0.0, 0.0, 1.0], [1.0, 0.0, 0.0]])
    assert sample_word(probs, ITOS, np.random.default_rng(0)) == "ab"


def test_the_number_falls_into_a_stretch_of_the_line():
    probs = np.array([[0.2, 0.5, 0.3]] * 3)  # the ends are 0.2, 0.7 and 1
    assert sample_word(probs, ITOS, Dice(0.69, 0.71, 0.3, 0.1)) == "aba"


def test_each_symbol_is_drawn_from_the_row_of_the_one_before():
    probs = np.array([[0.0, 0.0, 1.0], [0.9, 0.1, 0.0], [0.0, 1.0, 0.0]])
    assert sample_word(probs, ITOS, Dice(0.5, 0.5, 0.95, 0.5)) == "baa"


def test_one_number_for_each_symbol_and_the_end():
    probs = np.array([[0.0, 1.0, 0.0], [0.5, 0.5, 0.0], [1.0, 0.0, 0.0]])
    dice = Dice(0.1, 0.9, 0.9, 0.1, 0.7)
    assert sample_word(probs, ITOS, dice) == "aaa"
    assert dice.used == 4


def test_a_border_belongs_to_the_stretch_behind_it():
    # The mark has the probability 0 here, so not even a 0 may lead to it.
    probs = np.array([[0.0, 0.5, 0.5], [1.0, 0.0, 0.0], [1.0, 0.0, 0.0]])
    assert sample_word(probs, ITOS, Dice(0.0, 0.3)) == "a"
    assert sample_word(probs, ITOS, Dice(0.5, 0.3)) == "b"


def test_a_word_that_does_not_end_is_cut_off():
    probs = np.array([[0.0, 1.0, 0.0], [0.0, 1.0, 0.0], [0.0, 1.0, 0.0]])
    dice = Dice(*[0.5] * 10)
    assert sample_word(probs, ITOS, dice, max_len=7) == "a" * 7
    assert dice.used == 7
    assert len(sample_word(probs, ITOS, np.random.default_rng(0))) == 50


def test_rows_that_are_a_little_short_of_1():
    probs = np.array([[0.0, 0.5, 0.4999999]] * 3)
    assert sample_word(probs, ITOS, Dice(0.99999999), max_len=1) == "b"


def test_it_draws_as_often_as_the_table_says():
    probs = np.array([[0.0, 0.7, 0.3], [1.0, 0.0, 0.0], [1.0, 0.0, 0.0]])
    rng = np.random.default_rng(1)
    words = [sample_word(probs, ITOS, rng) for _ in range(4000)]
    assert abs(words.count("a") / 4000 - 0.7) < 0.03
    assert words.count("a") + words.count("b") == 4000
