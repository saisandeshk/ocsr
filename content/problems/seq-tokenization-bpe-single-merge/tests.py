from _load import load_solution

_module = load_solution(__file__)
get_pair_frequencies, merge_pair, single_step = (
    _module.get_pair_frequencies,
    _module.merge_pair,
    _module.bpe_single_merge_step,
)


def test_neighbors_are_counted_over_all_words():
    counts = get_pair_frequencies([["a", "b", "a", "b"], ["a", "b"]])
    assert counts == {("a", "b"): 3, ("b", "a"): 1}


def test_two_words_are_not_neighbors():
    counts = get_pair_frequencies([["a", "b"], ["c", "d"]])
    assert ("b", "c") not in counts


def test_words_of_one_piece_or_none_have_no_pairs():
    assert get_pair_frequencies([["a"], []]) == {}


def test_pieces_of_several_letters_count_as_one():
    assert get_pair_frequencies([["th", "e"], ["t", "h", "e"]]) == {
        ("th", "e"): 1,
        ("t", "h"): 1,
        ("h", "e"): 1,
    }


def test_a_pair_is_glued_wherever_it_stands():
    corpus = [["a", "b", "c"], ["c", "a", "b"], ["b", "a"]]
    assert merge_pair(corpus, ("a", "b")) == [["ab", "c"], ["c", "ab"], ["b", "a"]]


def test_a_piece_is_glued_only_once_and_from_the_left():
    assert merge_pair([["a", "a", "a"]], ("a", "a")) == [["aa", "a"]]
    assert merge_pair([["a"] * 5], ("a", "a")) == [["aa", "aa", "a"]]


def test_letters_inside_of_a_piece_are_not_touched():
    # "all" + "ow" contains the letters l and o side by side, but not the pieces.
    assert merge_pair([["all", "ow"], ["l", "o"]], ("l", "o")) == [
        ["all", "ow"],
        ["lo"],
    ]


def test_the_most_frequent_pair_is_merged():
    corpus = [["h", "u", "g"], ["p", "u", "g"], ["h", "u", "g", "s"]]
    new, pair = single_step(corpus)
    assert pair == ("u", "g")
    assert new == [["h", "ug"], ["p", "ug"], ["h", "ug", "s"]]


def test_of_equally_frequent_ones_the_last_in_the_alphabet():
    _, pair = single_step([["a", "b"], ["x", "y"], ["m", "n"]])
    assert pair == ("x", "y")


def test_the_corpus_that_was_passed_in_stays():
    corpus = [["a", "b"], ["a", "b", "c"]]
    single_step(corpus)
    assert corpus == [["a", "b"], ["a", "b", "c"]]
