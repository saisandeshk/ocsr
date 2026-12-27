import random

from _load import load_solution

_module = load_solution(__file__)
whitespace_tokenize, char_tokenize, word_tokenize = (
    _module.whitespace_tokenize,
    _module.char_tokenize,
    _module.word_tokenize,
)


def test_white_space_of_any_kind_and_length_is_one_cut():
    assert whitespace_tokenize("to be") == ["to", "be"]
    assert whitespace_tokenize("  to   be,\n\tor not ") == ["to", "be,", "or", "not"]


def test_characters_one_by_one_with_the_blanks():
    assert char_tokenize("a b!") == ["a", " ", "b", "!"]


def test_an_empty_text_has_no_pieces():
    assert whitespace_tokenize("") == whitespace_tokenize(" \n ") == []
    assert char_tokenize("") == []
    assert word_tokenize("") == []


def test_letters_digits_and_signs_are_kept_apart():
    assert word_tokenize("abc123!?") == ["abc", "123", "!?"]
    assert word_tokenize("it's") == ["it", "'", "s"]


def test_one_blank_goes_along_with_what_follows():
    assert word_tokenize("to be, 5 ...") == ["to", " be", ",", " 5", " ..."]


def test_of_several_blanks_only_the_last_goes_along():
    assert word_tokenize("a  b") == ["a", " ", " b"]
    assert word_tokenize("a    b") == ["a", "   ", " b"]
    assert word_tokenize("a  ") == ["a", "  "]


def test_a_new_line_stays_by_itself():
    assert word_tokenize("a\nb") == ["a", "\n", "b"]
    assert word_tokenize("a\n\n  b") == ["a", "\n\n ", " b"]


def test_letters_of_other_alphabets_and_the_underscore():
    assert word_tokenize("café жук 漢字") == ["café", " жук", " 漢字"]
    assert word_tokenize("snake_case") == ["snake", "_", "case"]


def test_the_pieces_are_the_text_again():
    rng = random.Random(0)
    for _ in range(300):
        text = "".join(rng.choice("ab1 2\n\t.,_é  ") for _ in range(rng.randint(0, 30)))
        assert "".join(word_tokenize(text)) == text
