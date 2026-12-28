import pytest

from _load import load_solution

_module = load_solution(__file__)
encode, build_inverse_vocab, decode = (
    _module.encode,
    _module.build_inverse_vocab,
    _module.decode,
)

VOCAB = {"<unk>": 0, "the": 1, "cat": 2, "sat": 3}


def test_a_text_becomes_numbers():
    assert encode("the cat sat", VOCAB) == [1, 2, 3]


def test_what_is_unknown_becomes_the_number_of_the_unknown():
    assert encode("the dog sat", VOCAB) == [1, 0, 3]
    assert encode("a b", {"b": 0, "?": 9}, unk_token="?") == [9, 0]


def test_the_vocabulary_turned_around():
    assert build_inverse_vocab(VOCAB) == {0: "<unk>", 1: "the", 2: "cat", 3: "sat"}


def test_numbers_become_a_text():
    assert decode([1, 2, 3], VOCAB) == "the cat sat"
    assert decode([3], VOCAB) == "sat"


def test_nothing_in_and_nothing_out():
    assert encode("", VOCAB) == []
    assert decode([], VOCAB) == ""


def test_numbers_survive_the_way_there_and_back():
    ids = [2, 1, 1, 3, 2]
    assert encode(decode(ids, VOCAB), VOCAB) == ids


def test_a_text_survives_only_with_single_blanks_and_known_words():
    back = lambda text: decode(encode(text, VOCAB), VOCAB)
    assert back("the cat sat") == "the cat sat"
    assert back("  the\ncat   sat ") == "the cat sat"
    assert back("the cat, sat") == "the <unk> sat"


def test_a_number_without_a_piece_is_an_error():
    with pytest.raises(KeyError):
        decode([1, 99], VOCAB)
