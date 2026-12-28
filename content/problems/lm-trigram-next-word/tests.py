import numpy as np

from _load import load_solution

following = load_solution(__file__).trigram_next_distribution

CATS = [
    ["the", "cat", "sat"],
    ["the", "cat", "ran"],
    ["the", "cat", "sat"],
    ["a", "dog", "ran"],
]


def table(*args, **more):
    vocab, probs = following(*args, **more)
    return dict(zip(vocab, probs, strict=True))


def test_the_vocabulary_is_sorted_and_has_the_end_mark():
    vocab, _ = following(CATS, "the", "cat")
    assert vocab == ["</s>", "a", "cat", "dog", "ran", "sat", "the"]


def test_what_followed_the_pair_by_hand():
    got = table(CATS, "the", "cat")
    assert np.isclose(got["sat"], 3 / 10)
    assert np.isclose(got["ran"], 2 / 10)
    assert np.isclose(got["dog"], 1 / 10)


def test_both_words_of_the_pair_matter():
    got = table([["x", "b", "one"], ["y", "b", "two"]], "x", "b", alpha=0.01)
    assert got["one"] > 0.9
    assert got["two"] < 0.02


def test_the_start_marks_say_how_sentences_begin():
    first = table(CATS, "<s>", "<s>", alpha=1e-9)
    assert np.isclose(first["the"], 0.75)
    assert np.isclose(first["a"], 0.25)
    second = table(CATS, "<s>", "the", alpha=1e-9)
    assert np.isclose(second["cat"], 1)


def test_the_end_can_follow_too():
    assert np.isclose(table(CATS, "cat", "sat", alpha=1e-9)["</s>"], 1)


def test_a_pair_that_was_never_seen_makes_all_words_equal():
    _, probs = following(CATS, "sat", "the")
    assert np.allclose(probs, 1 / 7)


def test_no_group_of_three_leads_into_the_next_sentence():
    got = table([["a", "b"], ["c"]], "b", "</s>", alpha=1.0)
    assert np.allclose(list(got.values()), 1 / 4)


def test_the_probabilities_add_up_to_1_and_the_input_stays():
    sentences = [["a", "b", "a", "b", "c"], []]
    for alpha in (0.01, 1.0, 50.0):
        _, probs = following(sentences, "a", "b", alpha)
        assert np.isclose(probs.sum(), 1)
    assert sentences == [["a", "b", "a", "b", "c"], []]
