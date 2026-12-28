import random
import time

from _load import load_solution

mod = load_solution(__file__)
class_ids, unique, vocabulary = mod.class_ids, mod.unique, mod.vocabulary

NAMES = [a + b for a in "qwertzuiop" for b in "asdfghjkl"]


def test_three_classes_from_a_to_z():
    assert (
        class_ids(["dog", "cat", "dog", "bird"]) == {"bird": 0, "cat": 1, "dog": 2}
        and class_ids([]) == {}
    )


def test_ninety_classes_are_in_order():
    # By chance, a set would have this order once in 10**138 runs.
    assert class_ids(NAMES) == {name: i for i, name in enumerate(sorted(NAMES))}


def test_the_order_of_the_input_changes_no_number():
    rng, words = random.Random(0), NAMES * 2 + NAMES[:30]
    mixed = rng.sample(words, len(words))
    assert class_ids(words) == class_ids(mixed) and vocabulary(words, 50) == vocabulary(
        mixed, 50
    )


def test_capital_letters_come_first():
    assert class_ids(["b", "A", "a", "B"]) == {"A": 0, "B": 1, "a": 2, "b": 3}


def test_unique_items_in_the_order_of_appearance():
    assert (
        unique(["dog", "cat", "dog", "bird", "cat"]) == ["dog", "cat", "bird"]
        and unique([]) == []
    )
    assert unique(NAMES + NAMES[::-1]) == NAMES


def test_items_that_cannot_be_compared():
    assert unique([None, "a", 3, None, (1, 2), 3]) == [None, "a", 3, (1, 2)]


def test_forty_thousand_different_items():
    items = [str(i) for i in range(40_000)] * 2
    began = time.process_time()
    assert unique(items) == items[:40_000] and time.process_time() - began < 2


def test_the_most_frequent_word_is_number_zero():
    assert vocabulary("b a c b a b".split(), 3) == {"b": 0, "a": 1, "c": 2}


def test_equally_frequent_words_go_from_a_to_z():
    assert vocabulary("z y x z a y x".split(), 3) == {"x": 0, "y": 1, "z": 2}
    assert vocabulary("d c b a".split(), 2) == {"a": 0, "b": 1}


def test_a_vocabulary_larger_than_the_text():
    assert (
        vocabulary(["b", "a", "b"], 10) == {"b": 0, "a": 1}
        and vocabulary(["b"], 0) == {}
    )
