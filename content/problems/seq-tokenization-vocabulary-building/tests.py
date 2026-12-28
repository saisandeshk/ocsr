from _load import load_solution

_module = load_solution(__file__)
build_vocabulary, encode_with_unk = _module.build_vocabulary, _module.encode_with_unk


def test_the_most_frequent_comes_first_after_the_unknown():
    assert build_vocabulary([["x", "z", "z", "x", "z", "a"]]) == {
        "<unk>": 0,
        "z": 1,
        "x": 2,
        "a": 3,
    }


def test_equally_frequent_ones_are_in_alphabetical_order():
    vocab = build_vocabulary([["c", "a", "b", "c", "b", "a", "z"]])
    assert list(vocab) == ["<unk>", "a", "b", "c", "z"]


def test_the_texts_are_counted_together():
    vocab = build_vocabulary([["a", "b"], ["b", "c"], ["b", "c"]], min_freq=2)
    assert vocab == {"<unk>": 0, "b": 1, "c": 2}


def test_the_numbers_have_no_gap_where_something_was_left_out():
    vocab = build_vocabulary([["a"] * 5 + ["b"] + ["c"] * 3 + ["d"] * 2], min_freq=2)
    assert sorted(vocab.values()) == [0, 1, 2, 3]


def test_the_order_of_the_texts_does_not_matter():
    texts = [["b", "a"], ["c", "a"], ["d", "b"]]
    assert build_vocabulary(texts) == build_vocabulary(texts[::-1])


def test_an_unknown_token_that_stands_in_the_text_keeps_its_number():
    vocab = build_vocabulary([["<unk>", "<unk>", "<unk>", "a"]])
    assert vocab == {"<unk>": 0, "a": 1}
    assert build_vocabulary([["a"]], unk_token="[UNK]") == {"[UNK]": 0, "a": 1}


def test_no_texts_leave_only_the_unknown():
    assert build_vocabulary([]) == {"<unk>": 0}
    assert build_vocabulary([[], []]) == {"<unk>": 0}


def test_known_and_unknown_pieces_get_their_numbers():
    vocab = {"<unk>": 0, "a": 1, "b": 2}
    assert encode_with_unk(["b", "x", "a", "y"], vocab) == [2, 0, 1, 0]
    assert encode_with_unk([], vocab) == []


def test_the_number_of_the_unknown_is_looked_up():
    assert encode_with_unk(["a", "x"], {"a": 0, "?": 7}, unk_token="?") == [0, 7]
